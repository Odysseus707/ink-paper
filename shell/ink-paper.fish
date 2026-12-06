# Ink & Paper for fish: prompt, live syntax colours, ghost suggestions, boot readout.
# Installed to ~/.config/fish/conf.d/. Does nothing while `ink-paper off`.
# Prompt style: INK_PROMPT=A (bracket), B (HUD strip), C (minimal), or `ink-paper prompt B`.

status is-interactive; or exit
test -e $HOME/.local/state/ink-paper/on; or exit

set -gx LS_COLORS 'rs=0:no=0:fi=0:di=1:ln=2:mh=0:pi=2:so=2:do=2:bd=2:cd=2:or=31:mi=31:su=7:sg=7:ca=0:tw=1:ow=1:st=1:ex=4;33'
set -gx GREP_COLORS 'ms=1;31:mc=1;31:sl=:cx=:fn=2:ln=2:bn=2:se=2'

if not set -q INK_PROMPT
    if test -r $HOME/.config/ink-paper/prompt
        set -g INK_PROMPT (cat $HOME/.config/ink-paper/prompt)
    else
        set -g INK_PROMPT A
    end
end

# Colours use the terminal palette, so they follow light/dark mode by themselves:
# normal = ink/paper, red = riso red, yellow = tan, brblack = ghost grey.
set -g fish_color_normal normal
set -g fish_color_command --bold
set -g fish_color_keyword --bold
set -g fish_color_param normal
set -g fish_color_option normal
set -g fish_color_quote yellow
set -g fish_color_escape yellow
set -g fish_color_redirection brblack
set -g fish_color_end brblack
set -g fish_color_operator normal
set -g fish_color_error red
set -g fish_color_comment brblack
set -g fish_color_autosuggestion brblack
set -g fish_color_valid_path --underline
set -g fish_color_search_match --reverse
set -g fish_color_selection --reverse
set -g fish_color_cancel brblack
set -g fish_color_history_current --bold
set -g fish_color_cwd normal
set -g fish_color_user normal
set -g fish_color_host normal
set -g fish_color_status red
set -g fish_pager_color_prefix --bold
set -g fish_pager_color_completion normal
set -g fish_pager_color_description brblack
set -g fish_pager_color_progress --reverse
set -g fish_pager_color_selected_background --reverse

function fish_greeting
    if not set -q INK_BOOTED; and test "$TERM_PROGRAM" != vscode; and test -r $HOME/.local/share/ink-paper/boot.sh
        set -gx INK_BOOTED 1
        bash $HOME/.local/share/ink-paper/boot.sh "fish "(string split -f1,2 . $version | string join .)
    end
end

function __ink_dur
    set -l s $argv[1]
    if test $s -lt 60
        echo {$s}s
    else if test $s -lt 3600
        echo (math --scale=0 "$s / 60")m (math "$s % 60")s
    else
        echo (math --scale=0 "$s / 3600")h (math --scale=0 "$s % 3600 / 60")m
    end
end

function __ink_postexec --on-event fish_postexec
    set -g __ink_ran 1
end

function fish_prompt
    set -l e $status
    set -l fail
    set -l took
    if set -q __ink_ran
        set -e __ink_ran
        test $e -ne 0; and set fail "× $e"
        test $CMD_DURATION -ge 3000; and set took (__ink_dur (math --scale=0 "$CMD_DURATION / 1000"))
    end
    set -l branch (git symbolic-ref --quiet --short HEAD 2>/dev/null; or git rev-parse --short HEAD 2>/dev/null)
    set -l dirty
    if test -n "$branch"; and test -n "$(git status --porcelain --ignore-submodules=dirty 2>/dev/null | head -c1)"
        set dirty 1
    end
    set -l time (date +%H:%M)
    set -l path (string replace -r -- '^'(string escape --style=regex $HOME) '~' $PWD)
    set -l name (basename $PWD)
    test "$PWD" = "$HOME"; and set name '~'

    set -l F \e'[2m'
    set -l R \e'[31m'
    set -l B \e'[1m'
    set -l I \e'[7m'
    set -l N \e'[0m'
    set -l D ''
    set -l D2 ''
    if test -n "$dirty"
        set D "$R *$N"
        set D2 "$R*$N"
    end

    switch $INK_PROMPT
        case B b
            set -l l "$I -- "(string upper $name)" -- $N"
            test -n "$branch"; and set l "$l  $branch$D"
            test -n "$fail"; and set l "$l  $R$fail$N"
            test -n "$took"; and set l "$l  $F$took$N"
            set -l pad (math $COLUMNS - (string length --visible -- $l) - (string length -- $time) - 4)
            if test $pad -gt 2
                set l "$l  $F"(string repeat -n $pad ─)"$N  $F$time$N"
            end
            printf '%s\n%s ' $l "$B❯$N"
        case C c
            set -l l ''
            test -n "$fail"; and set l "$R×$e$N "
            set l "$l$B$name$N"
            test -n "$branch"; and set l "$l$F $branch$N$D2"
            printf '%s › ' $l
        case '*'
            set -l l "$F┌$N $B$path$N"
            test -n "$branch"; and set l "$l  $F"'['"$N$branch$D$F"']'"$N"
            set -l r ''
            test -n "$took"; and set r "$F""took $took$N  "
            test -n "$fail"; and set r "$r$R$fail$N  "
            set r "$r$F$time$N"
            set -l pad (math $COLUMNS - (string length --visible -- $l) - (string length --visible -- $r) - 1)
            if test $pad -ge 2
                set l "$l"(string repeat -n $pad ' ')"$r"
            end
            printf '%s\n%s ' $l "$F└$N"
    end
end
