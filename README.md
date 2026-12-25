# Claude Sessions Dashboard

A tiny, dependency-free dashboard that lists all your [Claude Code](https://claude.com/claude-code) sessions with their **session ID**, **title** and **last prompt**, so you never have to remember a session ID to `claude --resume` it.

- Dashboard UI: stat tiles (total, active today, this week, projects), a 14-day "sessions started" chart, session cards, project filter, sorting, dark mode
- Title: your `/rename` title, else Claude's auto-generated title, else the first message
- One-click **copy ID** and **copy resume command**
- Live search over title, context, project and ID; auto-refreshes every 10s
- Read-only: mounts `~/.claude/projects` with `:ro`
- Python standard library only, runs in a ~50 MB Alpine container

## Run

```bash
docker compose up -d --build
```

Open <http://localhost:8765>. The container restarts automatically after a reboot.

Stop it with `docker compose down`.

## Custom hostname via Traefik (optional)

If you already run a Traefik v3 proxy, use the override file and add `127.0.0.1 claude.sessions` to `/etc/hosts`:

```bash
docker compose -f docker-compose.yml -f docker-compose.traefik.yml up -d
```

## Privacy

Session transcripts can contain sensitive data. The port is bound to `127.0.0.1` only and nothing is sent anywhere. Don't expose it on a public interface.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `CLAUDE_PROJECTS_DIR` | `/data/projects` | Where session `.jsonl` files are read from inside the container |

## License

MIT
