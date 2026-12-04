# The crew's tools, one module each, as CrewAI lays a crew out. custom_tool.py wraps the resume tools
# as CrewAI BaseTools and is the only module here that imports CrewAI; every other tool is a plain
# script or `python -m employmentcrew.tools.<name>` command that /employ runs under Claude Code.
