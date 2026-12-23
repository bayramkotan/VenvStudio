"""`vs completion`: shell completion scripts (F54)."""

import sys
from src.commands.common import (
    COMMANDS)
from src.commands.project import PROJECT_SUB

# Split out of src/cli.py (B17), which imports and re-exports everything here:
# `from src.cli import ...` keeps working and there is one place to look.


PRESET_SUB = ("list", "install", "remove")
CONFIG_SUB = ("list", "get", "set")
TOOLS_SUB = ("install", "remove")
GLOBAL_FLAGS = ("--help", "--version", "--verbose", "--quiet")
EXPORT_FORMATS = ("requirements", "dockerfile", "compose", "pyproject",
                  "conda", "json")

COMPLETION_SHELLS = ("bash", "zsh", "fish")


def completion_script(shell: str) -> str:
    """The completion script for `shell`, as text.

    Hand-written rather than argcomplete, because argcomplete is a runtime
    dependency that would be installed for every user to serve the few who
    wire up completion -- and it has to be activated per shell anyway, so
    it buys no convenience here.

    Scope is deliberately the command tree and the global flags: those are
    fixed and can be completed with no work at all. Environment names are
    NOT completed. Doing that means running VenvStudio on every Tab, and a
    shell that pauses to scan ~/.cache/pypoetry before drawing the next
    character is worse than one that completes a little less. The help text
    says so rather than leaving the gap to be discovered.
    """
    _cmds = " ".join(COMMANDS)
    _flags = " ".join(GLOBAL_FLAGS)
    _pre = " ".join(PRESET_SUB)
    _cfg = " ".join(CONFIG_SUB)
    _fmts = " ".join(EXPORT_FORMATS)
    _prj = " ".join(PROJECT_SUB)
    _tls = " ".join(TOOLS_SUB)

    if shell == "bash":
        return f"""# VenvStudio completion for bash.
# Install:  vs completion bash > ~/.local/share/bash-completion/completions/vs
_venvstudio_complete() {{
    local cur prev
    cur="${{COMP_WORDS[COMP_CWORD]}}"
    prev="${{COMP_WORDS[COMP_CWORD-1]}}"
    if [ "$prev" = "preset" ]; then
        COMPREPLY=( $(compgen -W "{_pre}" -- "$cur") )
        return
    fi
    if [ "$prev" = "config" ]; then
        COMPREPLY=( $(compgen -W "{_cfg}" -- "$cur") )
        return
    fi
    if [ "$COMP_CWORD" -eq 2 ] && [ "$prev" = "project" ]; then
        COMPREPLY=( $(compgen -W "{_prj}" -- "$cur") )
        return
    fi
    if [ "$COMP_CWORD" -eq 2 ] && [ "$prev" = "tools" ]; then
        COMPREPLY=( $(compgen -W "{_tls}" -- "$cur") )
        return
    fi
    if [ "$prev" = "-f" ] || [ "$prev" = "--format" ]; then
        COMPREPLY=( $(compgen -W "{_fmts}" -- "$cur") )
        return
    fi
    if [ "$COMP_CWORD" -eq 1 ]; then
        COMPREPLY=( $(compgen -W "{_cmds} {_flags}" -- "$cur") )
        return
    fi
    COMPREPLY=( $(compgen -W "{_flags}" -- "$cur") )
}}
complete -F _venvstudio_complete vs
complete -F _venvstudio_complete venvstudio
"""

    if shell == "zsh":
        return f"""#compdef vs venvstudio
# VenvStudio completion for zsh.
# Install:  vs completion zsh > ~/.zfunc/_vs    (with ~/.zfunc on $fpath)
_venvstudio() {{
    local -a cmds
    cmds=({_cmds})
    if (( CURRENT == 2 )); then
        _describe 'command' cmds
        _arguments '*:flag:({_flags})'
        return
    fi
    if [[ "${{words[2]}}" == "preset" ]] && (( CURRENT == 3 )); then
        local -a sub
        sub=({_pre})
        _describe 'preset command' sub
        return
    fi
    if [[ "${{words[2]}}" == "config" ]] && (( CURRENT == 3 )); then
        local -a sub
        sub=({_cfg})
        _describe 'config command' sub
        return
    fi
    if [[ "${{words[2]}}" == "project" ]] && (( CURRENT == 3 )); then
        local -a sub
        sub=({_prj})
        _describe 'project command' sub
        return
    fi
    if [[ "${{words[2]}}" == "tools" ]] && (( CURRENT == 3 )); then
        local -a sub
        sub=({_tls})
        _describe 'tools command' sub
        return
    fi
    if [[ "${{words[CURRENT-1]}}" == "-f" || "${{words[CURRENT-1]}}" == "--format" ]]; then
        local -a fmts
        fmts=({_fmts})
        _describe 'format' fmts
        return
    fi
    _arguments '*:flag:({_flags})'
}}
compdef _venvstudio vs
compdef _venvstudio venvstudio
"""

    if shell == "fish":
        _lines = ["# VenvStudio completion for fish.",
                  "# Install:  vs completion fish > ~/.config/fish/completions/vs.fish"]
        for _bin in ("vs", "venvstudio"):
            _lines.append(f"complete -c {_bin} -f")
            for _c in COMMANDS:
                _lines.append(
                    f"complete -c {_bin} -n '__fish_use_subcommand' "
                    f"-a '{_c}'")
            for _p in PRESET_SUB:
                _lines.append(
                    f"complete -c {_bin} -n '__fish_seen_subcommand_from "
                    f"preset' -a '{_p}'")
            for _c in CONFIG_SUB:
                _lines.append(
                    f"complete -c {_bin} -n '__fish_seen_subcommand_from "
                    f"config' -a '{_c}'")
            for _parent, _subs in (("project", PROJECT_SUB),
                                   ("tools", TOOLS_SUB)):
                _lines.append(
                    f"complete -c {_bin} -n '__fish_seen_subcommand_from "
                    f"{_parent}' -a '{' '.join(_subs)}'")
            _lines.append(
                f"complete -c {_bin} -n '__fish_seen_subcommand_from export' "
                f"-s f -l format -a '{' '.join(EXPORT_FORMATS)}'")
            for _f in GLOBAL_FLAGS:
                _lines.append(
                    f"complete -c {_bin} -l '{_f.lstrip(chr(45))}'")
        return "\n".join(_lines) + "\n"

    raise ValueError(f"unknown shell: {shell}")


def _cmd_completion(args) -> int:
    try:
        print(completion_script(args.shell), end="")
    except ValueError as _e:
        print(str(_e), file=sys.stderr)
        return 2
    return 0
