# Bash completion for worklog
# Install: source this file or copy to /etc/bash_completion.d/ or ~/.bash_completion
#
#   echo "source ~/.bamboo/skills/work-assistant/scripts/completion/wl-completion.bash" >> ~/.bashrc
#

_worklog() {
    local cur prev opts commands
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    
    commands="setup add update list-pending list done today daily-review weekly-review summary config-show config-add install"
    
    # Types, statuses, priorities for completion
    local types="development meeting document analysis communication support test other"
    local statuses="in-analysis in-progress done"
    local priorities="low medium high unknown"
    local formats="json table"
    local sort_by="date priority"
    
    # If no command yet, suggest commands
    if [[ ${COMP_CWORD} -eq 1 ]]; then
        COMPREPLY=( $(compgen -W "${commands}" -- ${cur}) )
        return 0
    fi
    
    local command="${COMP_WORDS[1]}"
    
    # Complete flags based on command
    case "${command}" in
        setup)
            COMPREPLY=( $(compgen -W "--path" -- ${cur}) )
            ;;
        add)
            case "${prev}" in
                --type)
                    COMPREPLY=( $(compgen -W "${types}" -- ${cur}) )
                    ;;
                --status)
                    COMPREPLY=( $(compgen -W "${statuses}" -- ${cur}) )
                    ;;
                --priority)
                    COMPREPLY=( $(compgen -W "${priorities}" -- ${cur}) )
                    ;;
                --date|--duration|--content|--tags|--note)
                    # No completion for free-text fields
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--date --content --type --duration --status --priority --tags --note" -- ${cur}) )
                    ;;
            esac
            ;;
        update)
            case "${prev}" in
                --type)
                    COMPREPLY=( $(compgen -W "${types}" -- ${cur}) )
                    ;;
                --status)
                    COMPREPLY=( $(compgen -W "${statuses}" -- ${cur}) )
                    ;;
                --priority)
                    COMPREPLY=( $(compgen -W "${priorities}" -- ${cur}) )
                    ;;
                --id|--match|--content|--duration|--tags|--note)
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--id --match --content --type --duration --status --priority --tags --note" -- ${cur}) )
                    ;;
            esac
            ;;
        list-pending)
            case "${prev}" in
                --sort-by)
                    COMPREPLY=( $(compgen -W "${sort_by}" -- ${cur}) )
                    ;;
                --format)
                    COMPREPLY=( $(compgen -W "${formats}" -- ${cur}) )
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--sort-by --format" -- ${cur}) )
                    ;;
            esac
            ;;
        list)
            case "${prev}" in
                --format)
                    COMPREPLY=( $(compgen -W "${formats}" -- ${cur}) )
                    ;;
                --date|--from|--to)
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--date --from --to --format" -- ${cur}) )
                    ;;
            esac
            ;;
        done)
            case "${prev}" in
                --id|--match)
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--id --match" -- ${cur}) )
                    ;;
            esac
            ;;
        daily-review|weekly-review)
            case "${prev}" in
                --format)
                    COMPREPLY=( $(compgen -W "${formats}" -- ${cur}) )
                    ;;
                --date)
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--date --format" -- ${cur}) )
                    ;;
            esac
            ;;
        summary)
            case "${prev}" in
                --format)
                    COMPREPLY=( $(compgen -W "${formats}" -- ${cur}) )
                    ;;
                --from|--to)
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--from --to --format" -- ${cur}) )
                    ;;
            esac
            ;;
        config-add)
            case "${prev}" in
                --field)
                    COMPREPLY=( $(compgen -W "statuses types priorities" -- ${cur}) )
                    ;;
                --value)
                    ;;
                *)
                    COMPREPLY=( $(compgen -W "--field --value" -- ${cur}) )
                    ;;
            esac
            ;;
        today|config-show|install)
            # No flags
            ;;
    esac
    
    return 0
}

# Register for both 'worklog' and 'wl' aliases
complete -F _worklog worklog
complete -F _worklog wl
