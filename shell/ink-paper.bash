# Ink & Paper for bash: prompt, ls/grep colours, boot readout.
# Installed to ~/.bashrc.d/ (Fedora's ~/.bashrc loads that folder). Does nothing while
# `ink-paper off`. Pick a prompt with INK_PROMPT=A (bracket), B (HUD strip) or C (minimal):
# put e.g. `export INK_PROMPT=B` in ~/.bashrc, or run `ink-paper prompt B`.

[[ $- == *i* ]] || return
[[ -e $HOME/.local/state/ink-paper/on ]] || return
[[ -n $__INK_LOADED ]] && return
__INK_LOADED=1

# ink colours for ls / grep: folders bold, programs underlined tan, links faint, broken red
export LS_COLORS='rs=0:no=0:fi=0:di=1:ln=2:mh=0:pi=2:so=2:do=2:bd=2:cd=2:or=31:mi=31:su=7:sg=7:ca=0:tw=1:ow=1:st=1:ex=4;33'
export GREP_COLORS='ms=1;31:mc=1;31:sl=:cx=:fn=2:ln=2:bn=2:se=2'

[[ -r $HOME/.config/ink-paper/prompt ]] && : "${INK_PROMPT:=$(<"$HOME/.config/ink-paper/prompt")}"
: "${INK_PROMPT:=A}"

# boot readout once per terminal window (not inside VS Code or nested shells)
if [[ -z $INK_BOOTED && $TERM_PROGRAM != vscode && -r $HOME/.local/share/ink-paper/boot.sh ]]; then
    export INK_BOOTED=1
    bash "$HOME/.local/share/ink-paper/boot.sh" "bash ${BASH_VERSION%.*}"
fi

__ink_dur() {
    local s=$1
    if (( s < 60 )); then echo "${s}s"
    elif (( s < 3600 )); then echo "$((s / 60))m $((s % 60))s"
    else echo "$((s / 3600))h $((s % 3600 / 60))m"; fi
}

# PS0 is expanded just before a command runs: note the start time (prints nothing)
# (added to the end of PS0, after the terminal's own markers that Fedora puts there)
PS0+='${PS1:$((__ink_t0=EPOCHSECONDS)):0}'

__ink_prompt() {
    local e=$? took="" fail="" time branch="" dirty=""
    if [[ -n $__ink_t0 ]]; then
        (( e != 0 )) && fail="× $e"
        (( EPOCHSECONDS - __ink_t0 >= 3 )) && took=$(__ink_dur $((EPOCHSECONDS - __ink_t0)))
        __ink_t0=
    fi
    branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null || git rev-parse --short HEAD 2>/dev/null)
    [[ -n $branch && -n $(git status --porcelain --ignore-submodules=dirty 2>/dev/null | head -c1) ]] && dirty=1
    printf -v time '%(%H:%M)T' -1

    # \001..\002 tell readline these bytes take no space on screen
    local F=$'\001\e[2m\002' R=$'\001\e[31m\002' B=$'\001\e[1m\002' I=$'\001\e[7m\002' N=$'\001\e[0m\002'
    local path=${PWD/#$HOME/\~} name=${PWD##*/}
    [[ $PWD == "$HOME" ]] && name="~"
    [[ $PWD == / ]] && name="/"
    local l lp r rp pad sp cols=${COLUMNS:-80}

    case $INK_PROMPT in
    B|b)
        local up=${name^^}
        l="$I -- $up -- $N"; lp=" -- $up -- "
        if [[ -n $branch ]]; then l+="  $branch${dirty:+$R *$N}"; lp+="  $branch${dirty:+ *}"; fi
        [[ -n $fail ]] && { l+="  $R$fail$N"; lp+="  $fail"; }
        [[ -n $took ]] && { l+="  $F$took$N"; lp+="  $took"; }
        pad=$(( cols - ${#lp} - ${#time} - 4 ))
        if (( pad > 2 )); then
            printf -v sp '%*s' "$pad" ''
            l+="  $F${sp// /─}$N  $F$time$N"
        fi
        __ink_ps="$l"$'\n'"$B❯$N "
        ;;
    C|c)
        l=""
        [[ -n $fail ]] && l+="$R×${fail#× }$N "
        l+="$B$name$N"
        [[ -n $branch ]] && l+="$F $branch$N${dirty:+$R*$N}"
        __ink_ps="$l › "
        ;;
    *)
        l="$F┌$N $B$path$N"; lp="┌ $path"
        if [[ -n $branch ]]; then
            l+="  $F[$N$branch${dirty:+$R *$N}$F]$N"; lp+="  [$branch${dirty:+ *}]"
        fi
        r=""; rp=""
        [[ -n $took ]] && { r+="${F}took $took$N  "; rp+="took $took  "; }
        [[ -n $fail ]] && { r+="$R$fail$N  "; rp+="$fail  "; }
        r+="$F$time$N"; rp+=$time
        pad=$(( cols - ${#lp} - ${#rp} - 1 ))
        if (( pad >= 2 )); then printf -v sp '%*s' "$pad" ''; l+="$sp$r"; fi
        __ink_ps="$l"$'\n'"$F└$N "
        ;;
    esac
}

# run before any existing prompt hooks (keeps the terminal's own "open tab here" hook working)
PROMPT_COMMAND=(__ink_prompt "${PROMPT_COMMAND[@]}")
PS1='${__ink_ps}'
