from codetrace.analyze import analyze_sources


def analyze(files: dict[str, str], configs: dict[str, str] | None = None):
    return analyze_sources({path: text.encode() for path, text in files.items()}, configs)


def links(project, kind=None):
    return {(e.src, e.dst) for e in project.edges if kind in (None, e.kind)}


def routes(project):
    return {(r.method, r.pattern): r for r in project.routes}
