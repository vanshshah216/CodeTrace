# CodeTrace

A platform that reads a software project and prepares its author for interview questions about it. Milestones 1 and 2 of 6 are built, and [stages 1 to 3 of 4](docs/06-milestone-3-design.md) of Milestone 3.

| Folder | What it holds |
|---|---|
| [guides](guides) | One PDF per finished milestone: what was built, where the code is and how it works. **Start here** |
| [analyzer](analyzer) | The program, its tests and its accuracy checks |
| [docs](docs) | Research, design, build order, test results and the [security check](docs/05-security.md) |

## Try it

You need [uv](https://docs.astral.sh/uv/). Open a terminal in the `analyzer` folder:

```powershell
uv run codetrace ..\guides\source\example --route "POST /api/orders"
uv run codetrace quiz ..\guides\source\example
uv run codetrace interview ..\guides\source\example
uv run pytest
```

Replace the example with a folder, a ZIP file or a public GitHub link to use your own project.

The first command prints how one click travels through the example shop. The second asks questions about it, and the third lets you answer in your own words. The last one runs the tests.
