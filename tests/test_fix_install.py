"""Real-Git contract tests for the standalone install repair helper (no Docker).
Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Personal learning/revision resource, not an official PeopleCert publication.
All transport is local: the DECLARED origin remains the official GitHub URL,
while repository-scoped Git url.*.insteadOf rewrites it to a temporary bare repo.
There is no helper TESTING flag, alternate-origin flag, or production bypass.
"""
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts" / "fix-install.sh"
OFFICIAL = "https://github.com/lalitnayyar/itilv5foundation.git"
BASH = shutil.which("bash")
GIT = shutil.which("git")


@unittest.skipUnless(BASH and GIT, "Bash and Git are required")
class FixInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="itil fix install tests ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "private home"
        self.home.mkdir()
        self.remote = self.base / "local remote.git"
        self.seed = self.base / "source publisher"
        self.repo = self.base / "checkout with spaces"
        self.helper = self.base / "itil-fix-install.sh"
        shutil.copyfile(HELPER, self.helper)
        self.env = dict(os.environ)
        for key in list(self.env):
            if key.startswith("GIT_"):
                del self.env[key]
        self.env.update({
            "HOME": str(self.home),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Helper Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Helper Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "LC_ALL": "C",
        })
        self.command(GIT, "init", "--bare", "--initial-branch=main", str(self.remote))
        self.command(GIT, "init", "--initial-branch=main", str(self.seed))
        initial = {
            ".gitignore": ".env\nlogs/\nbackups/\nignored-folder/\n",
            "settings.txt": "original settings\n",
            "staged.txt": "original staged\n",
            "both.txt": "one\ntwo\nthree\n",
            "tool.sh": "#!/bin/sh\nprintf 'example\\n'\n",
            "scripts/manage.sh": "#!/bin/sh\ntouch \"$HOME/management-was-executed\"\n",
        }
        for name, text in initial.items():
            path = self.seed / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git(self.seed, "add", ".")
        self.git(self.seed, "commit", "-m", "initial")
        self.git(self.seed, "remote", "add", "origin", str(self.remote))
        self.git(self.seed, "push", "origin", "main")
        self.command(GIT, "clone", str(self.remote), str(self.repo))
        self.git(self.repo, "remote", "set-url", "origin", OFFICIAL)
        self.git(self.repo, "config", f"url.{self.remote}.insteadOf", OFFICIAL)
        self.git(self.repo, "config", "core.fileMode", "true")
        self.original_head = self.git(self.repo, "rev-parse", "HEAD")

    def command(self, *args, cwd=None, env=None, check=True):
        result = subprocess.run(args, cwd=cwd, env=env or self.env,
                                text=True, capture_output=True, timeout=30)
        if check and result.returncode:
            self.fail(f"Command failed: {args!r}\n{result.stdout}\n{result.stderr}")
        return result

    def git(self, directory, *args):
        return self.command(GIT, "-C", str(directory), *args).stdout.strip()

    def run_helper(self, *args, repo=None, env=None):
        result = self.command(BASH, str(self.helper), "--repo", str(repo or self.repo),
                              *args, env=env, check=False)
        self.assertFalse((self.home / "management-was-executed").exists())
        return result

    def advance(self, changes=None):
        for name, text in (changes or {"release.txt": "new release\n"}).items():
            path = self.seed / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git(self.seed, "add", ".")
        self.git(self.seed, "commit", "-m", "remote update")
        self.git(self.seed, "push", "origin", "main")
        return self.git(self.seed, "rev-parse", "HEAD")

    def stash_oids(self):
        return self.git(self.repo, "stash", "list", "--format=%H").splitlines()

    def recovery_dirs(self, home=None):
        return sorted((home or self.home).glob("itil-fix-install-recovery.*"))

    def output(self, result):
        return result.stdout + result.stderr

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, self.output(result))

    def assert_refused_without_stash(self, result):
        self.assertNotEqual(result.returncode, 0, self.output(result))
        self.assertEqual(self.stash_oids(), [])
        self.assertEqual(self.recovery_dirs(), [])
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), self.original_head)

    def assert_private_evidence(self, expected_oid):
        directories = self.recovery_dirs()
        self.assertEqual(len(directories), 1)
        recovery = directories[0]
        self.assertFalse(recovery.is_relative_to(self.repo))
        self.assertEqual(stat.S_IMODE(recovery.stat().st_mode), 0o700)
        for item in recovery.iterdir():
            self.assertTrue(item.is_file())
            self.assertEqual(stat.S_IMODE(item.stat().st_mode), 0o600, str(item))
        self.assertEqual((recovery / "stash-oid.txt").read_text().strip(), expected_oid)
        self.assertIn("head_before=" + self.original_head,
                      (recovery / "metadata.txt").read_text())
        return recovery

    def ignored_files(self):
        values = {
            ".env": "PRIVATE_ENV_TOKEN=do-not-print-env-secret\n",
            "logs/app.log": "do-not-print-log-secret\n",
            "backups/local.tar": "do-not-print-backup-secret\n",
        }
        for name, value in values.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value)
        return values

    def test_default_check_dirty_fetches_but_does_not_edit(self):
        target = self.advance()
        (self.repo / "settings.txt").write_text("private content never printed\n")
        (self.repo / "new note.txt").write_text("private untracked content\n")
        before = self.git(self.repo, "status", "--porcelain=v1", "--untracked-files=all")
        result = self.run_helper()
        self.assert_success(result)
        self.assertIn("Mode: --check", result.stdout)
        self.assertIn("settings.txt", result.stdout)
        self.assertIn("new note.txt", result.stdout)
        self.assertNotIn("private content never printed", self.output(result))
        self.assertNotIn("private untracked content", self.output(result))
        self.assertIn("Would save private recovery", result.stdout)
        self.assertEqual(self.git(self.repo, "rev-parse", "origin/main"), target)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), self.original_head)
        self.assertEqual(self.git(self.repo, "status", "--porcelain=v1", "--untracked-files=all"), before)
        self.assertEqual(self.stash_oids(), [])
        self.assertEqual(self.recovery_dirs(), [])
        self.assertNotIn("Next management command", result.stdout)

    def test_explicit_check_clean_update_is_read_only(self):
        self.advance()
        result = self.run_helper("--check")
        self.assert_success(result)
        self.assertIn("Clean checkout", result.stdout)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), self.original_head)
        self.assertFalse((self.repo / "release.txt").exists())
        self.assertEqual(self.recovery_dirs(), [])

    def test_apply_dirty_preserves_staging_untracked_ignored_and_exact_stash(self):
        ignored = self.ignored_files()
        target = self.advance()
        (self.repo / "settings.txt").write_text("do-not-print-tracked-secret\n")
        (self.repo / "staged.txt").write_text("do-not-print-staged-secret\n")
        self.git(self.repo, "add", "staged.txt")
        (self.repo / "both.txt").write_text("staged one\ntwo\nthree\n")
        self.git(self.repo, "add", "both.txt")
        (self.repo / "both.txt").write_text("staged one\nunstaged two\nthree\n")
        (self.repo / "untracked with spaces.txt").write_text("do-not-print-untracked-secret\n")
        before_status = self.git(self.repo, "status", "--porcelain=v1", "--untracked-files=all")
        before_index = self.git(self.repo, "diff", "--cached", "--binary")
        before_worktree = self.git(self.repo, "diff", "--binary")
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), target)
        self.assertEqual(self.git(self.repo, "status", "--porcelain=v1", "--untracked-files=all"), before_status)
        self.assertEqual(self.git(self.repo, "diff", "--cached", "--binary"), before_index)
        self.assertEqual(self.git(self.repo, "diff", "--binary"), before_worktree)
        self.assertEqual((self.repo / "untracked with spaces.txt").read_text(), "do-not-print-untracked-secret\n")
        for name, value in ignored.items():
            self.assertEqual((self.repo / name).read_text(), value)
        self.assertNotIn("do-not-print-", self.output(result))
        oids = self.stash_oids()
        self.assertEqual(len(oids), 1)
        self.assertIn(oids[0], self.output(result))
        recovery = self.assert_private_evidence(oids[0])
        self.assertEqual((recovery / "index.patch").read_text().strip(), before_index)
        self.assertEqual((recovery / "worktree.patch").read_text().strip(), before_worktree)
        self.assertEqual(self.git(self.repo, "show", f"{oids[0]}^3:untracked with spaces.txt"),
                         "do-not-print-untracked-secret")
        self.assertIn("--index", result.stdout)
        self.assertIn("bash scripts/manage.sh", result.stdout)
        self.assertNotIn("install --mode direct", result.stdout)
        self.assertIn("explicit consent", result.stdout)

    def test_existing_stash_is_retained_and_new_oid_is_exact(self):
        (self.repo / "settings.txt").write_text("older stashed change\n")
        self.git(self.repo, "stash", "push", "-m", "older user stash")
        old_oid = self.stash_oids()[0]
        self.advance()
        (self.repo / "staged.txt").write_text("new local change\n")
        result = self.run_helper("--apply")
        self.assert_success(result)
        oids = self.stash_oids()
        self.assertEqual(len(oids), 2)
        self.assertEqual(oids[1], old_oid)
        self.assertNotEqual(oids[0], old_oid)
        self.assert_private_evidence(oids[0])
        self.assertIn("itil-fix-install-", self.git(self.repo, "show", "-s", "--format=%s", oids[0]))

    def test_clean_apply_updates_without_stash_or_evidence(self):
        ignored = self.ignored_files()
        target = self.advance()
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), target)
        self.assertEqual(self.stash_oids(), [])
        self.assertEqual(self.recovery_dirs(), [])
        self.assertEqual(self.git(self.repo, "status", "--porcelain=v1"), "")
        for name, value in ignored.items():
            self.assertEqual((self.repo / name).read_text(), value)
        self.assertIn("bash scripts/manage.sh", result.stdout)
        self.assertNotIn("install --mode direct", result.stdout)

    def test_equal_dirty_apply_is_noop_and_retains_existing_stash(self):
        (self.repo / "settings.txt").write_text("old stash\n")
        self.git(self.repo, "stash", "push", "-m", "keep me")
        old_oid = self.stash_oids()[0]
        ignored = self.ignored_files()
        (self.repo / "staged.txt").write_text("staged local\n")
        self.git(self.repo, "add", "staged.txt")
        (self.repo / "notes.txt").write_text("untracked local\n")
        before = self.git(self.repo, "status", "--porcelain=v1", "--untracked-files=all")
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertIn("No stash or pull is necessary", result.stdout)
        self.assertNotIn("Pulling --ff-only", result.stdout)
        self.assertEqual(self.stash_oids(), [old_oid])
        self.assertEqual(self.recovery_dirs(), [])
        self.assertEqual(self.git(self.repo, "status", "--porcelain=v1", "--untracked-files=all"), before)
        for name, value in ignored.items():
            self.assertEqual((self.repo / name).read_text(), value)

    def test_equal_clean_apply_and_check_are_noops(self):
        for args in (("--apply",), ("--check",)):
            with self.subTest(args=args):
                result = self.run_helper(*args)
                self.assert_success(result)
                self.assertIn("Already at latest main", result.stdout)
                self.assertNotIn("Pulling --ff-only", result.stdout)
                self.assertEqual(self.stash_oids(), [])
                self.assertEqual(self.recovery_dirs(), [])

    def test_non_main_refused_before_fetch_or_stash(self):
        self.advance()
        self.git(self.repo, "checkout", "-b", "feature")
        (self.repo / "settings.txt").write_text("dirty local\n")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("branch main", self.output(result))
        self.assertNotIn("Fetching", result.stdout)

    def test_detached_head_refused_before_stash(self):
        self.git(self.repo, "checkout", "--detach", "HEAD")
        (self.repo / "settings.txt").write_text("dirty local\n")
        self.assert_refused_without_stash(self.run_helper("--apply"))

    def test_divergent_main_refused_before_stash(self):
        self.advance()
        (self.repo / "local commit.txt").write_text("local\n")
        self.git(self.repo, "add", "local commit.txt")
        self.git(self.repo, "commit", "-m", "local divergent commit")
        self.original_head = self.git(self.repo, "rev-parse", "HEAD")
        (self.repo / "settings.txt").write_text("dirty preserved\n")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("ahead or divergent", self.output(result))
        self.assertEqual((self.repo / "settings.txt").read_text(), "dirty preserved\n")

    def test_local_main_ahead_refused_before_stash(self):
        (self.repo / "local.txt").write_text("local\n")
        self.git(self.repo, "add", "local.txt")
        self.git(self.repo, "commit", "-m", "ahead only")
        self.original_head = self.git(self.repo, "rev-parse", "HEAD")
        (self.repo / "settings.txt").write_text("dirty\n")
        self.assert_refused_without_stash(self.run_helper("--apply"))

    def test_conflict_stops_and_retains_exact_stash_evidence(self):
        ignored = self.ignored_files()
        target = self.advance({"settings.txt": "remote conflicting settings\n"})
        (self.repo / "settings.txt").write_text("local conflicting settings\n")
        (self.repo / "personal note.txt").write_text("untracked recovery\n")
        result = self.run_helper("--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Resolve manually", self.output(result))
        self.assertNotIn("Next management command", result.stdout)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), target)
        oids = self.stash_oids()
        self.assertEqual(len(oids), 1)
        recovery = self.assert_private_evidence(oids[0])
        self.assertIn(oids[0], result.stderr)
        self.assertIn(str(recovery), result.stderr)
        self.assertIn("stash apply --index " + oids[0], result.stderr)
        self.assertIn("settings.txt", self.git(self.repo, "diff", "--name-only", "--diff-filter=U"))
        self.assertEqual(self.git(self.repo, "show", f"{oids[0]}:settings.txt"), "local conflicting settings")
        self.assertEqual(self.git(self.repo, "show", f"{oids[0]}^3:personal note.txt"), "untracked recovery")
        for name, value in ignored.items():
            self.assertEqual((self.repo / name).read_text(), value)

    def test_staged_conflict_stops_without_losing_original_index(self):
        target = self.advance({"staged.txt": "remote staged conflict\n"})
        (self.repo / "staged.txt").write_text("local staged conflict\n")
        self.git(self.repo, "add", "staged.txt")
        result = self.run_helper("--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), target)
        oid = self.stash_oids()[0]
        self.assert_private_evidence(oid)
        self.assertEqual(self.git(self.repo, "show", f"{oid}^2:staged.txt"), "local staged conflict")
        self.assertNotIn("Next management command", result.stdout)

    def test_staged_and_unstaged_filemode_only_are_reported_and_restored(self):
        self.advance()
        (self.repo / "tool.sh").chmod(0o755)
        (self.repo / "staged.txt").chmod(0o755)
        self.git(self.repo, "add", "staged.txt")
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertIn("unstaged filemode-only: tool.sh", result.stdout)
        self.assertIn("staged filemode-only: staged.txt", result.stdout)
        self.assertTrue((self.repo / "tool.sh").stat().st_mode & stat.S_IXUSR)
        self.assertTrue((self.repo / "staged.txt").stat().st_mode & stat.S_IXUSR)
        self.assertEqual(self.git(self.repo, "diff", "--cached", "--name-only"), "staged.txt")
        self.assertEqual(self.git(self.repo, "diff", "--name-only"), "tool.sh")

    def test_content_plus_mode_is_not_reported_as_mode_only(self):
        (self.repo / "tool.sh").write_text("#!/bin/sh\necho modified\n")
        (self.repo / "tool.sh").chmod(0o755)
        result = self.run_helper("--check")
        self.assert_success(result)
        self.assertNotIn("filemode-only: tool.sh", result.stdout)
        self.assertNotIn("echo modified", self.output(result))

    def test_symlink_repo_is_resolved_to_physical_checkout(self):
        self.advance()
        (self.repo / "settings.txt").write_text("local preserved\n")
        link = self.base / "link with spaces"
        link.symlink_to(self.repo, target_is_directory=True)
        result = self.run_helper("--apply", repo=link)
        self.assert_success(result)
        self.assertIn("Repository: " + str(self.repo.resolve()), result.stdout)
        self.assert_private_evidence(self.stash_oids()[0])
        self.assertEqual((self.repo / "settings.txt").read_text(), "local preserved\n")

    def test_home_inside_repo_is_refused_before_stash(self):
        self.advance()
        (self.repo / "settings.txt").write_text("local\n")
        unsafe_home = self.repo / "private-home"
        unsafe_home.mkdir()
        env = dict(self.env, HOME=str(unsafe_home))
        result = self.run_helper("--apply", env=env)
        self.assert_refused_without_stash(result)
        self.assertIn("inside the repository", self.output(result))
        self.assertEqual(self.recovery_dirs(unsafe_home), [])
        self.assertEqual((self.repo / "settings.txt").read_text(), "local\n")

    def test_symlink_home_inside_repo_is_refused(self):
        self.advance()
        (self.repo / "settings.txt").write_text("local\n")
        unsafe_home = self.repo / "private-home"
        unsafe_home.mkdir()
        link = self.base / "home-link"
        link.symlink_to(unsafe_home, target_is_directory=True)
        result = self.run_helper("--apply", env=dict(self.env, HOME=str(link)))
        self.assert_refused_without_stash(result)
        self.assertIn("inside the repository", self.output(result))

    def test_ignored_file_collision_refused_before_stash(self):
        ignored = self.ignored_files()
        (self.seed / ".env").write_text("remote env\n")
        self.git(self.seed, "add", "-f", ".env")
        self.git(self.seed, "commit", "-m", "remote starts tracking env")
        self.git(self.seed, "push", "origin", "main")
        (self.repo / "settings.txt").write_text("local dirty\n")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("collide with ignored local path", self.output(result))
        self.assertEqual((self.repo / ".env").read_text(), ignored[".env"])

    def test_ignored_directory_ancestor_collision_refused(self):
        (self.repo / "logs").mkdir()
        (self.repo / "logs" / "secret.log").write_text("retain\n")
        (self.seed / "logs").write_text("remote now tracks a file called logs\n")
        self.git(self.seed, "add", "-f", "logs")
        self.git(self.seed, "commit", "-m", "ancestor collision")
        self.git(self.seed, "push", "origin", "main")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("ancestor of ignored path", self.output(result))
        self.assertEqual((self.repo / "logs" / "secret.log").read_text(), "retain\n")

    def test_empty_ignored_directory_is_not_replaced_by_remote_file(self):
        (self.repo / "logs").mkdir()
        (self.seed / "logs").write_text("remote file replacing empty directory\n")
        self.git(self.seed, "add", "-f", "logs")
        self.git(self.seed, "commit", "-m", "empty directory collision")
        self.git(self.seed, "push", "origin", "main")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertTrue((self.repo / "logs").is_dir())
        self.assertIn("collide with ignored local path", self.output(result))

    def test_noncolliding_tracked_file_can_coexist_with_ignored_directory(self):
        ignored = self.ignored_files()
        (self.seed / "logs").mkdir()
        (self.seed / "logs" / "README.txt").write_text("tracked documentation\n")
        self.git(self.seed, "add", "-f", "logs/README.txt")
        self.git(self.seed, "commit", "-m", "noncolliding documentation")
        self.git(self.seed, "push", "origin", "main")
        (self.repo / "settings.txt").write_text("local preserved\n")
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertEqual((self.repo / "logs" / "README.txt").read_text(), "tracked documentation\n")
        for name, value in ignored.items():
            self.assertEqual((self.repo / name).read_text(), value)

    def test_unusual_untracked_path_survives_without_content_disclosure(self):
        self.advance()
        name = "quote' tab\t newline\n note.txt"
        (self.repo / name).write_text("unusual-path-private-content\n")
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertEqual((self.repo / name).read_text(), "unusual-path-private-content\n")
        self.assertNotIn("unusual-path-private-content", self.output(result))
        self.assertEqual(len(self.stash_oids()), 1)

    def test_untracked_collision_stops_and_retains_untracked_stash(self):
        target = self.advance({"new.txt": "remote new file\n"})
        (self.repo / "new.txt").write_text("local untracked file\n")
        result = self.run_helper("--apply")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), target)
        oid = self.stash_oids()[0]
        self.assert_private_evidence(oid)
        self.assertEqual(self.git(self.repo, "show", f"{oid}^3:new.txt"), "local untracked file")
        self.assertEqual((self.repo / "new.txt").read_text(), "remote new file\n")
        self.assertNotIn("Next management command", result.stdout)

    def test_wrong_origin_refused_and_never_prints_credentials(self):
        self.git(self.repo, "remote", "set-url", "origin", "https://private-token@example.invalid/other.git")
        (self.repo / "settings.txt").write_text("dirty\n")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("Unexpected origin", self.output(result))
        self.assertNotIn("private-token", self.output(result))
        self.assertNotIn("Fetching", result.stdout)

    def test_official_ssh_url_accepted_with_local_transport(self):
        for url in ("git@github.com:lalitnayyar/itilv5foundation.git",
                    "ssh://git@github.com/lalitnayyar/itilv5foundation.git",
                    "https://github.com/lalitnayyar/itilv5foundation"):
            with self.subTest(url=url):
                self.git(self.repo, "remote", "set-url", "origin", url)
                self.git(self.repo, "config", "--add", f"url.{self.remote}.insteadOf", url)
                result = self.run_helper("--check")
                self.assert_success(result)
                self.assertEqual(self.git(self.repo, "config", "--get", "remote.origin.url"), url)

    def test_multiple_origin_urls_refused(self):
        self.git(self.repo, "config", "--add", "remote.origin.url", "https://example.invalid/other")
        self.assert_refused_without_stash(self.run_helper("--apply"))

    def test_fetch_failure_refused_before_stash(self):
        self.git(self.repo, "config", "--unset-all", f"url.{self.remote}.insteadOf")
        self.git(self.repo, "config", f"url.{self.base / 'nonexistent.git'}.insteadOf", OFFICIAL)
        (self.repo / "settings.txt").write_text("dirty preserved\n")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("Fetch failed", self.output(result))
        self.assertEqual((self.repo / "settings.txt").read_text(), "dirty preserved\n")

    def test_active_git_operation_refused_before_stash(self):
        (self.repo / ".git" / "MERGE_HEAD").write_text(self.original_head + "\n")
        result = self.run_helper("--apply")
        self.assert_refused_without_stash(result)
        self.assertIn("Active Git operation", self.output(result))
        self.assertNotIn("Fetching", result.stdout)

    def test_argument_validation_and_help(self):
        cases = [(), ("--apply",), ("--repo",), ("--repo", ""),
                 ("--repo", "--apply"), ("--repo", str(self.repo), "--bogus"),
                 ("--repo", str(self.repo), "--apply", "--check"),
                 ("--repo", str(self.repo), "--apply", "--apply"),
                 ("--repo", str(self.repo), "--repo", str(self.repo)),
                 ("--repo", str(self.base / "missing")),
                 ("--repo", str(self.home)),
                 ("--repo", str(self.repo / "scripts")),
                 ("--repo", str(self.repo / "settings.txt"))]
        for args in cases:
            with self.subTest(args=args):
                result = self.command(BASH, str(self.helper), *args, check=False)
                self.assertNotEqual(result.returncode, 0, self.output(result))
                self.assertNotIn("Fetching", result.stdout)
        for option in ("--help", "-h"):
            result = self.command(BASH, str(self.helper), option, check=False)
            self.assert_success(result)
            self.assertIn("--repo DIRECTORY", result.stdout)
            self.assertIn("Default", result.stdout)
            self.assertIn("not an official PeopleCert publication", result.stdout)
        self.assertEqual(self.stash_oids(), [])
        self.assertEqual(self.recovery_dirs(), [])

    def test_apply_needs_neither_docker_nor_python(self):
        self.advance()
        (self.repo / "settings.txt").write_text("local\n")
        minimal_bin = self.base / "minimal commands"
        minimal_bin.mkdir()
        for name in ("bash", "git", "mktemp", "chmod", "date", "sh"):
            binary = shutil.which(name)
            self.assertIsNotNone(binary)
            (minimal_bin / name).symlink_to(binary)
        env = dict(self.env, PATH=str(minimal_bin))
        result = self.run_helper("--apply", env=env)
        self.assert_success(result)
        self.assert_private_evidence(self.stash_oids()[0])

    def test_pull_rebase_and_autostash_config_cannot_expand_scope(self):
        self.git(self.repo, "config", "pull.rebase", "true")
        self.git(self.repo, "config", "merge.autostash", "true")
        self.git(self.repo, "config", "rebase.autostash", "true")
        self.advance()
        (self.repo / "settings.txt").write_text("preserved\n")
        self.git(self.repo, "add", "settings.txt")
        result = self.run_helper("--apply")
        self.assert_success(result)
        self.assertEqual(len(self.stash_oids()), 1)
        self.assertEqual(self.git(self.repo, "diff", "--cached", "--name-only"), "settings.txt")

    def test_personal_resource_and_bash_portability_contract(self):
        script = HELPER.read_text()
        test_file = Path(__file__).read_text()
        for text in (script, test_file):
            for term in ("Lalit Nayyar", "lalitnayyar@gmail.com", "+971508320336",
                         "+919595353336", "not an official PeopleCert publication"):
                self.assertIn(term, text)
        self.command(BASH, "-n", str(self.helper))
        self.assertNotRegex(script, r"\b(?:declare|local)\s+-A\b|\bmapfile\b|\breadarray\b")
        self.assertNotRegex(script, r"(?m)^\s*(?:docker|python3?|git\s+(?:reset|clean))\s")
        self.assertNotRegex(script, r"git\s+stash\s+(?:pop|drop|clear)\b")
        self.assertNotIn("--force", script)
        self.assertNotIn("TESTING=", script)


if __name__ == "__main__":
    unittest.main()
