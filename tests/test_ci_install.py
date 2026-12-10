"""#289: tools/ci_install.sh, the install step of every job on GitHub. ffmpeg with its about 100 packages is a download of
   66 MB in every job; on 9 and 10 Dec 2026 that download stopped a deploy. The script is run here with stand-ins for
   sudo, timeout, apt-get, dpkg, python and sleep (a folder put first in PATH), which write down how they were called.
   No browser, no network, nothing is installed. `FFMPEG_BIN` gives ffmpeg another name, so a real ffmpeg on the
   machine does not count."""
import os, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
FAKE_FF = 'printf "#!/bin/sh\\necho ffmpeg version test\\n" > "$BIN/somo-ffmpeg"; chmod +x "$BIN/somo-ffmpeg"'
STUBS = {
    'sudo': 'exec "$@"',
    'timeout': 'shift 2; exec "$@"',                      # timeout --kill-after=10 <seconds> <command …>
    'sleep': 'exit 0',
    'python': 'echo "python $*" >> "$LOG"',
    # apt-get: `update` always works; `install` as APT says: ok | second (only with Ubuntu's own archive) | fail
    'apt-get': '''echo "apt-get $*" >> "$LOG"
case " $* " in *" install "*) ;; *) exit 0 ;; esac
case "$APT" in fail) echo "E: Unable to locate package ffmpeg"; exit 100 ;;
  second) case "$*" in *Dir::Etc::sourcelist=*) ;; *) echo "E: Unable to locate package ffmpeg"; exit 100 ;; esac ;; esac
for a in "$@"; do case "$a" in Dir::Cache::archives=*) d=${a#*=}; touch "$d/ffmpeg_1.deb" "$d/libav_1.deb" "$d/lock" ;; esac; done
''' + FAKE_FF,
    'dpkg': 'echo "dpkg $*" >> "$LOG"\n[ "$DPKG" = ok ] || { echo "dpkg: error"; exit 1; }\n' + FAKE_FF,
}

def run(tmp_path, *args, apt='ok', dpkg='ok', debs=None, there=False):
    b = tmp_path / 'bin'; b.mkdir()
    for name, body in STUBS.items():
        f = b / name; f.write_text('#!/bin/bash\n' + body + '\n'); f.chmod(0o755)
    (tmp_path / 'os-release').write_text('VERSION_CODENAME=testy\n')
    log = tmp_path / 'log'; log.write_text('')
    env = {**os.environ, 'PATH': '%s:%s' % (b, os.environ['PATH']), 'BIN': str(b), 'LOG': str(log), 'APT': apt, 'DPKG': dpkg,
           'FFMPEG_BIN': 'somo-ffmpeg', 'OS_RELEASE': str(tmp_path / 'os-release'), 'TMPDIR': str(tmp_path)}
    env.pop('FFMPEG_DEBS', None); env.pop('FFMPEG_SECOND_WAY', None)
    if debs is not None: env['FFMPEG_DEBS'] = str(debs)
    if there: subprocess.run(['bash', '-c', FAKE_FF], env=env, check=True)
    r = subprocess.run(['bash', str(ROOT / 'tools' / 'ci_install.sh')] + list(args), env=env, capture_output=True, text=True, timeout=60)
    return r, log.read_text().splitlines()

def test_a_job_that_never_calls_ffmpeg_does_not_install_it(tmp_path):
    r, log = run(tmp_path, '--no-ffmpeg', 'pytest', 'playwright', apt='fail')
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(log) == 1 and log[0].startswith('python -m pip install') and log[0].endswith('pytest playwright')

def test_ffmpeg_that_is_there_is_not_installed_again(tmp_path):
    r, log = run(tmp_path, 'fonttools', there=True, apt='fail')
    assert r.returncode == 0 and 'ffmpeg is there: ffmpeg version test' in r.stdout
    assert [l.split()[0] for l in log] == ['python']

def test_kept_packages_are_installed_without_any_download(tmp_path):
    d = tmp_path / 'debs'; d.mkdir(); (d / 'ffmpeg_1.deb').write_text('x'); (d / 'libav_1.deb').write_text('x')
    r, log = run(tmp_path, 'fonttools', debs=d, apt='fail')            # apt-get would fail: it must not be needed
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'no download' in r.stdout
    assert [l.split()[0] for l in log] == ['dpkg', 'python']
    assert log[0] == 'dpkg -i %s %s' % (d / 'ffmpeg_1.deb', d / 'libav_1.deb')

def test_without_kept_packages_the_download_fills_the_folder(tmp_path):
    d = tmp_path / 'debs'; d.mkdir()
    r, log = run(tmp_path, 'fonttools', debs=d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert [l.split()[:2] for l in log] == [['apt-get', 'update'], ['apt-get', 'install'], ['python', '-m']]
    assert all('Dir::Cache::archives=%s' % d in l for l in log[:2]) and 'ffmpeg' in log[1].split()
    assert sorted(p.name for p in d.iterdir()) == ['ffmpeg_1.deb', 'libav_1.deb']      # only packages: no lock, no partial/
    assert 'kept for the next runs: 2 packages' in r.stdout

def test_kept_packages_that_do_not_install_fall_back_to_the_download(tmp_path):
    d = tmp_path / 'debs'; d.mkdir(); (d / 'old_1.deb').write_text('x')
    r, log = run(tmp_path, debs=d, dpkg='fail')
    assert r.returncode == 0, r.stdout + r.stderr
    assert [l.split()[:2] for l in log] == [['dpkg', '-i'], ['apt-get', 'update'], ['apt-get', 'install']]
    assert 'the kept packages did not install' in r.stdout

def test_a_failed_try_is_followed_by_ubuntus_own_archive_with_fresh_lists(tmp_path):
    # 10 Dec 2026: "Unable to locate package ffmpeg" three times, against the same package lists of the runner's sources
    r, log = run(tmp_path, 'fonttools', apt='second')
    assert r.returncode == 0, r.stdout + r.stderr
    assert [l.split()[:2] for l in log] == [['apt-get', 'update'], ['apt-get', 'install'], ['apt-get', 'update'], ['apt-get', 'install'], ['python', '-m']]
    lst = tmp_path / 'somo-ubuntu-archive.list'
    for l in log[2:4]: assert 'Dir::Etc::sourcelist=%s' % lst in l and 'Dir::Etc::sourceparts=-' in l, l
    assert all('Dir::Etc::sourcelist' not in l for l in log[:2])
    lines = lst.read_text().splitlines()
    assert [l.split()[-3:] for l in lines] == [['testy', 'main', 'universe'], ['testy-updates', 'main', 'universe'], ['testy-security', 'main', 'universe']]
    assert all('http://archive.ubuntu.com/ubuntu' in l and l.startswith('deb') for l in lines)
    assert 'Dir::Cache::archives' not in ' '.join(log)                  # no folder named: as before #289

def test_three_failed_tries_end_the_job_with_a_word(tmp_path):
    r, log = run(tmp_path, 'fonttools', apt='fail')
    assert r.returncode == 1 and '::error::ffmpeg could not be installed' in r.stdout
    assert [l.split()[1] for l in log] == ['update', 'install'] * 3      # the lists are read again before every try
    assert not any(l.startswith('python') for l in log)                  # nothing after it
