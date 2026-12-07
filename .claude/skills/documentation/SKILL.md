---
name: documentation
description: Keep project, deployment, operations, and portfolio documentation accurate.
---

# Documentation

- Document the architecture that actually exists, not an aspirational architecture as if already deployed.
- Keep README setup instructions reproducible and list prerequisites.
- Document environment variables without real secret values.
- Include local/EC2 run instructions, test commands, Docker build/run commands, deployment steps, rollback, and troubleshooting.
- Maintain architecture diagrams when components or traffic flow change.
- Document AWS resources, exposed ports, security assumptions, and cost risks.
- Record known limitations honestly, especially single-EC2 and kind limitations.
- Add screenshots only when they are genuine evidence from the running system.
- Keep a changelog or release notes if the project starts using tagged releases.
