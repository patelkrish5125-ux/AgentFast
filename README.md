# AgentFast

A standalone packaging of the AgentX Fast workflow. Four task owners work on separate files. A fifth agent checks each submission as it arrives. Requires an IDE with native parallel agents and direct notifications. Runtime scripts use Python 3.10+ with no pip dependencies.

## Install

Extract the folder and run `py -3 install.py` in PowerShell or `python3 install.py` on macOS or Linux. Restart the IDE and open a trusted project. If slash discovery is unavailable, run `py -3 "FULL_PATH_TO_AGENTFAST/install.py" --workflow` from the target project and reopen it.

Try `/agentfast Improve the dashboard layout, navigation, forms and charts. Verify each change.`

The local board uses .agentx/ in the target workspace. Ignore that directory in Git. Avoid concurrent AgentX and AgentFast runs in the same workspace. The optional Office preview requires AgentX Office from the separate AgentX package. For tiny tasks a single agent can cost less. No speed or token savings are guaranteed.

Run the installer with --upgrade to back up and replace a managed installation or --remove to move it to a backup. Use --workflow --remove in the target project to remove the fallback workflow.
