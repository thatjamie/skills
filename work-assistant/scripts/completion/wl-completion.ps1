# PowerShell completion for worklog
# Install: add to your PowerShell profile
#
#   Add-Content $PROFILE ". ~/.bamboo/skills/work-assistant/scripts/completion/wl-completion.ps1"
#
# Or copy to a module path and import.
#

Register-ArgumentCompleter -CommandName 'worklog', 'wl' -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)

    # Parse the command line
    $tokens = $commandAst.CommandElements | ForEach-Object { $_.Value }
    $command = if ($tokens.Count -ge 2) { $tokens[1] } else { "" }

    $commands = @(
        'setup', 'add', 'update', 'list-pending', 'list',
        'done', 'today', 'daily-review', 'weekly-review',
        'summary', 'config-show', 'config-add', 'install'
    )

    $types = @('development', 'meeting', 'document', 'analysis', 'communication', 'support', 'test', 'other')
    $statuses = @('in-analysis', 'in-progress', 'done')
    $priorities = @('low', 'medium', 'high', 'unknown')
    $formats = @('json', 'table')
    $sortOptions = @('date', 'priority')
    $fields = @('statuses', 'types', 'priorities')

    # If completing the command itself
    if ($tokens.Count -le 2 -and $wordToComplete -notmatch '^-') {
        $commands | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
            [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
        }
        return
    }

    # Check what flag is being completed
    $prevToken = if ($tokens.Count -ge 2) { $tokens[-2] } else { "" }

    switch ($command) {
        'setup' {
            @('--path') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
            }
        }
        'add' {
            switch ($prevToken) {
                '--type' { $types | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                '--status' { $statuses | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                '--priority' { $priorities | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--date', '--content', '--type', '--duration', '--status', '--priority', '--tags', '--note') |
                    Where-Object { $_ -like "$wordToComplete*" } |
                    ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_) }
                }
            }
        }
        'update' {
            switch ($prevToken) {
                '--type' { $types | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                '--status' { $statuses | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                '--priority' { $priorities | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--id', '--match', '--content', '--type', '--duration', '--status', '--priority', '--tags', '--note') |
                    Where-Object { $_ -like "$wordToComplete*" } |
                    ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_) }
                }
            }
        }
        'list-pending' {
            switch ($prevToken) {
                '--sort-by' { $sortOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                '--format' { $formats | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--sort-by', '--format') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
                    }
                }
            }
        }
        'list' {
            switch ($prevToken) {
                '--format' { $formats | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--date', '--from', '--to', '--format') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
                    }
                }
            }
        }
        'done' {
            @('--id', '--match') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
            }
        }
        'daily-review' {
            switch ($prevToken) {
                '--format' { $formats | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--date', '--format') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
                    }
                }
            }
        }
        'weekly-review' {
            switch ($prevToken) {
                '--format' { $formats | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--date', '--format') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
                    }
                }
            }
        }
        'summary' {
            switch ($prevToken) {
                '--format' { $formats | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--from', '--to', '--format') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
                    }
                }
            }
        }
        'config-add' {
            switch ($prevToken) {
                '--field' { $fields | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object { [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) } }
                default {
                    @('--field', '--value') | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterName', $_)
                    }
                }
            }
        }
    }
}
