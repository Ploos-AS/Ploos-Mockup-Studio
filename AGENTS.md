# Agent instructions

Use English for code and documentation. Keep changes small, tested and reproducible.
Never overwrite original artwork or templates. Do not commit customer assets, secrets, or unlicensed mockups.
Use Go for orchestration and Python for rendering. Keep the renderer independently testable. Prefer CPU-only dependencies and portable AMD64/ARM64 containers.
Validate image dimensions, file types, paths and resource limits. Never execute uploaded content. Bind local deployments to localhost by default; require authentication before remote exposure.
Add tests for each behavior and document actual verification results. Do not claim support for unimplemented features.
Read docs/SPECIFICATION.md before implementation. Start with v0.0.1, not the entire roadmap.
