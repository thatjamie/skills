#compdef worklog wl
# Zsh completion for worklog
# Install: copy to a directory in your fpath, or source directly
#
#   echo "fpath=(~/.bamboo/skills/work-assistant/scripts/completion \$fpath)" >> ~/.zshrc
#   echo "autoload -U compinit && compinit" >> ~/.zshrc
#
# Or simply:
#   source ~/.bamboo/skills/work-assistant/scripts/completion/wl-completion.zsh
#

_worklog() {
    local -a commands
    commands=(
        'setup:Initialize database directory and config'
        'add:Add a new work entry'
        'update:Update an existing entry'
        'list-pending:List pending entries'
        'list:List entries by date'
        'done:Mark an entry as done'
        "today:List today's entries"
        'daily-review:Generate daily review'
        'weekly-review:Generate weekly review'
        'summary:Generate time summary'
        'config-show:Show current configuration'
        'config-add:Add a value to config'
        'install:Install to PATH for global access'
    )

    local -a types statuses priorities formats sort_by
    types=(development meeting document analysis communication support test other)
    statuses=(in-analysis in-progress done)
    priorities=(low medium high unknown)
    formats=(json table)
    sort_by=(date priority)

    _arguments -C \
        '1:command:->command' \
        '*::arg:->args'

    case $state in
        command)
            _describe 'command' commands
            ;;
        args)
            local command=${words[1]}

            case $command in
                setup)
                    _arguments \
                        '--path[Database path]:path:_dirs'
                    ;;
                add)
                    _arguments \
                        '--date[Work date]:date:' \
                        '--content[Work content description]:content:' \
                        '--type[Work type]:type:('"${types[@]}"')' \
                        '--duration[Duration]:duration:' \
                        '--status[Status]:status:('"${statuses[@]}"')' \
                        '--priority[Priority]:priority:('"${priorities[@]}"')' \
                        '--tags[Comma-separated tags]:tags:' \
                        '--note[Additional notes]:note:'
                    ;;
                update)
                    _arguments \
                        '--id[Entry ID]:id:' \
                        '--match[Keyword to match]:keyword:' \
                        '--content[New content]:content:' \
                        '--type[New type]:type:('"${types[@]}"')' \
                        '--duration[New duration]:duration:' \
                        '--status[New status]:status:('"${statuses[@]}"')' \
                        '--priority[New priority]:priority:('"${priorities[@]}"')' \
                        '--tags[New tags]:tags:' \
                        '--note[New note]:note:'
                    ;;
                list-pending)
                    _arguments \
                        '--sort-by[Sort by]:sort:('"${sort_by[@]}"')' \
                        '--format[Output format]:format:('"${formats[@]}"')'
                    ;;
                list)
                    _arguments \
                        '--date[Single date]:date:' \
                        '--from[Start date]:date:' \
                        '--to[End date]:date:' \
                        '--format[Output format]:format:('"${formats[@]}"')'
                    ;;
                done)
                    _arguments \
                        '--id[Entry ID]:id:' \
                        '--match[Keyword to match]:keyword:'
                    ;;
                daily-review)
                    _arguments \
                        '--date[Date to review]:date:' \
                        '--format[Output format]:format:('"${formats[@]}"')'
                    ;;
                weekly-review)
                    _arguments \
                        '--date[Date within the week]:date:' \
                        '--format[Output format]:format:('"${formats[@]}"')'
                    ;;
                summary)
                    _arguments \
                        '--from[Start date]:date:' \
                        '--to[End date]:date:' \
                        '--format[Output format]:format:('"${formats[@]}"')'
                    ;;
                config-add)
                    _arguments \
                        '--field[Field to update]:field:(statuses types priorities)' \
                        '--value[Value to add]:value:'
                    ;;
                today|config-show|install)
                    # No arguments
                    ;;
            esac
            ;;
    esac
}

_worklog "$@"
