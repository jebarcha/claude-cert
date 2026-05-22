---
paths: ['src/api/**/*.ts']
---

# API Conventions

All endpoints must be prefixed with /v2/.
All responses must follow the { data, error, meta } envelope structure.
Validate all input parameters before processing.
