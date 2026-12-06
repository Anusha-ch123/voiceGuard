# Windows and VS Code

1. Download yubi-challenge-voiceguard-improved.zip. In File Explorer, right-click and select **Extract All**. In VS Code choose **File → Open Folder** and open the extracted yubi-challenge-voiceguard folder containing run.py.
2. Install Python 3.12 if needed. The verified interpreter was 3.12.16 on Linux. Check the Windows interpreter with `py -3.12 --version`. This project uses only the Python standard library. No npm, pip or API-key setup is required.
3. Use these commands in the VS Code PowerShell terminal.

| Task | PowerShell |
|---|---|
| Official sample | `py -3.12 run.py evaluate` |
| Launch interface | `py -3.12 run.py serve` |
| Independent demo database | `py -3.12 run.py serve --db demo.db --port 8081` |
| Run tests and refresh invariant report | `py -3.12 verify.py` |
| Fresh-set quality evaluation | `py -3.12 quality.py` |
| Regenerate benchmark including 100,000 calls | `py -3.12 benchmark.py` |
| Ingest packaged JSONL | `py -3.12 run.py ingest data/sample.jsonl` |
| Container build | `docker build -t voiceguard .` |
| Container sample after build | `docker run --rm voiceguard` |
| Count submission words | `(Get-Content -Raw SUBMISSION.md -Encoding UTF8 | Measure-Object -Word).Words` |

Open http://127.0.0.1:8080 or the chosen port. Follow docs/DEMO.md. Stop the server with Ctrl+C. Windows may report null peak RSS because its standard library lacks resource.getrusage. Docker Desktop needs to be running for container commands. The default container evaluates the sample and exits. The browser server is loopback-only by design.

## Publish and freeze

Confirm candidate spelling and paste your actual remote URL in SUBMISSION.md. Ask the coordinator how they want the final SHA supplied; the external message can contain the exact final hash. Create the reviewer-accessible empty GitHub repository. From the verified folder run the following before the deadline, replacing the URL placeholder.

    git init -b main
    git status
    git add .
    git diff --cached --stat
    git commit -m "Submit VoiceGuard AI for Yubi Problem 4"
    git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPOSITORY.git
    git push -u origin main
    git rev-parse HEAD
    git ls-remote origin refs/heads/main

Verify both hashes agree and that a reviewer can access the repository. Use the template in docs/HANDOFF.md to send the frozen SHA and URL by Sunday, 6 December 2026 at 5:00 PM IST. For an existing repository inspect its branch and remote first. These handoff commands were prepared for the candidate and have not been executed.
