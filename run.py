"""Run from the repository root with Python 3.13. First use installs local dependencies."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent


def bootstrap(offline):
    env = ROOT / '.venv'
    python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    pins = ROOT / 'requirements.txt'
    marker = env / '.synapse-ready'
    fingerprint = hashlib.sha256(pins.read_bytes()).hexdigest()
    if not python.exists():
        if offline:
            raise RuntimeError('First run requires internet. Run without --offline.')
        print('Creating a local Python environment...', flush=True)
        venv.EnvBuilder(with_pip=True).create(env)
    if not marker.exists() or marker.read_text() != fingerprint:
        if offline:
            raise RuntimeError('Dependencies need installation. Run without --offline.')
        subprocess.run([python, '-m', 'pip', 'install', '--disable-pip-version-check',
                        '--only-binary=:all:', '-r', pins], check=True)
        subprocess.run([python, '-m', 'pip', 'check'], check=True)
        marker.write_text(fingerprint)
    return python


def main():
    parser = argparse.ArgumentParser(description='SYNAPSE research partner discovery')
    parser.add_argument('--offline', action='store_true', help='Do not install or download anything')
    parser.add_argument("--ieum", action="store_true", help="Enable Korean and English discovery in Tunisia")
    tasks = parser.add_mutually_exclusive_group()
    tasks.add_argument('--check', action='store_true', help='Test every search option and exit')
    tasks.add_argument('--evaluate', action='store_true', help='Replay the public paraphrase and noise probes')
    tasks.add_argument('--benchmark', action='store_true', help='Run all ten methods and verify the report counts')
    tasks.add_argument('--timings', action='store_true', help='Repeat the warm CPU timing experiment')
    parser.add_argument('--no-browser', action='store_true', help='Run without opening a browser')
    parser.add_argument('--ready', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.ieum and (args.evaluate or args.benchmark or args.timings):
        parser.error('The published benchmark commands apply to the English edition. Use --ieum --check.')
    if not args.ready:
        if sys.version_info[:2] != (3, 13):
            raise RuntimeError('Use 64-bit Python 3.13 for the pinned environment.')
        python = bootstrap(args.offline)
        return subprocess.call([python, '-E', '-s', '-u', ROOT / 'run.py', '--ready', *sys.argv[1:]], cwd=ROOT)
    from e5_files import setup
    setup(download=not args.offline)
    from discover_app import launch, threadpool_limits
    with threadpool_limits(limits=1):
        if args.ieum:
            from ieum import assets, app
            assets.setup(download=not args.offline)
            app.start(check=args.check, open_browser=not args.no_browser)
        elif args.check:
            from test_release import smoke
            smoke()
        elif args.evaluate:
            from evaluate_public import replay
            replay()
        elif args.benchmark:
            from benchmarks.replay import benchmark
            benchmark()
        elif args.timings:
            from benchmarks.timings import measure
            measure()
        else:
            launch(public=True, open_browser=not args.no_browser)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f'SYNAPSE setup failed. {exc}')
