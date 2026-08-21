Text-to-SQL Clarifier

User
 ↓
Intent + Ambiguity Triage (GPT-OSS 20B)
 ↓
 ├── clarification
 ├── unsupported/write rejection
 └── clear read
        ↓
SQL Generation (GPT-OSS 120B)
        ↓
Pydantic / JSON Schema
        ↓
SQLGlot Guard
        ↓
SELECT-only PostgreSQL role
        ↓
Neon Postgres
        ↓
Grounded response summarization




Clarification Engine
Intent classification
unsupported_schema handling
GPT-OSS 20B triage
GPT-OSS 120B SQL generation
JSON Schema + Pydantic
SQLGlot AST validation
SELECT-only PostgreSQL role
Neon PostgreSQL
SQL repair
grounded answer generation
50-case benchmark
FastAPI authentication
rate limiting


