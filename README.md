# cdc-tool

Python CLI scaffold for cyber defense competition workflows.

Install (pipx from GitHub):

```bash
pipx install "git+https://github.com/corbeno/cdc-tool.git"
```

## Dev Setup - or if you don't want to use pipx

```bash
git clone https://github.com/corbeno/cdc-tool.git
cd cdc-tool
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .
```

After setup, run:

```bash
cdc --help
```

If `cdc` is not found, activate the virtual environment first:

```bash
source .venv/bin/activate
```

## Dev process

This project uses editable install (`pip install -e .`), so Python code changes are picked up immediately.

Typical loop:

1. Activate venv: `source .venv/bin/activate`
2. Edit files under `src/cdc/...`
3. Optional syntax check: `python -m compileall src`
4. Run command: `cdc nmap --team 1-2 --testrun`

Re-run `python -m pip install -e .` only when `pyproject.toml` or dependencies change.

Current command support:

- `nmap`
- `ssh`
- `--team`
- `--linux`
- `--windows`
- `--set-linux`
- `--set-windows`
- `--testrun`

SSH creds file format (`--creds`) uses one `username:password` pair per line.

## SSH usage

Single credential:

```bash
cdc ssh --team 1 --linux db --user root --password cdc
```

Shorthand aliases:

```bash
cdc ssh --team 1 --linux db -u root -p cdc
```

`--username` works as an alias for `--user`.

Creds file mode:

```bash
cdc ssh --linux 192.168.1.19 --creds testcreds.txt
```

Use either `--creds` or `--user/--password` (not both).

Creds file format:

```text
root:cdc
admin:pass123
```
