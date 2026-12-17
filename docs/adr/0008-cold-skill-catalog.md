# Discover cold skills through a repository index

Ageroot ships a directly invocable skill-catalog skill and keeps the project's optional cold dependencies in a separate APM installation, so existing skills retain direct invocation. After a successful install or update, the skill groups deployed skill entry points from the cold lockfile by source repository and fetches each GitHub repository description once per sync. A short Markdown index links to per-repository lists of installed skills and their instructions, keeping discovery portable as a single repository grows to dozens of skills.

An empty upstream description is valid. A network failure preserves the previous indexes. Reading the generated catalog requires only filesystem access.
