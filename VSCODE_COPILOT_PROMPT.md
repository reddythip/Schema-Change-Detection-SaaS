"""
COMPLETE PRODUCTION-READY VSCODE COPILOT PROMPT
Schema Change Detection SaaS - Full Implementation Guide

Copy and paste this entire prompt into VSCode Copilot for complete codebase generation.
This prompt contains EVERY detail needed to build production-ready code.

Instructions:
1. Open VSCode
2. Go to Copilot Chat (Cmd+Shift+I on Mac, Ctrl+Shift+I on Windows/Linux)
3. Copy-paste this entire prompt
4. Wait for Copilot to generate code files
5. Create files as suggested
6. Follow the implementation order
"""

# ============================================================================
# MAIN COPILOT PROMPT - PRODUCTION READY SCHEMA DETECTION SYSTEM
# ============================================================================

"""
TASK: Build a production-ready Schema Change Detection SaaS application with the following specifications:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TECHNOLOGY STACK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Backend:
- Framework: FastAPI (with Uvicorn)
- Database: PostgreSQL 12+
- ORM: SQLAlchemy 2.0+
- Async: asyncio, asyncpg
- Job Queue: Celery with Redis
- Caching: Redis
- Authentication: JWT (python-jose) with bcrypt
- Encryption: cryptography (Fernet)
- Testing: pytest, pytest-asyncio
- Logging: Python logging with JSON formatter
- Monitoring: Prometheus (prometheus-client)
- Schema Migrations: Alembic

Connectors:
- PostgreSQL: psycopg2 + asyncpg
- Snowflake: snowflake-connector-python

Frontend:
- Framework: Next.js 14+ with React 18
- Styling: Tailwind CSS
- State Management: Zustand
- HTTP Client: axios
- Notifications: react-hot-toast
- Icons: lucide-react
- Date Handling: date-fns

Deployment:
- Containerization: Docker
- Orchestration: Kubernetes (optional)
- CI/CD: GitHub Actions
- Cloud: AWS/GCP (optional)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CORE FEATURES REQUIRED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. MULTI-DATABASE SUPPORT:
   - PostgreSQL connection and schema fetching
   - Snowflake connection and schema fetching
   - Extensible pattern for adding more databases
   - Connection string encryption/decryption
   - Connection pooling optimization
   - Timeout and error handling for both

2. SCHEMA CHANGE DETECTION:
   - Capture table schemas at point-in-time (snapshots)
   - Compare old vs new schemas
   - Detect column additions
   - Detect column removals
   - Detect data type changes
   - Normalize type names across databases (varchar = character varying)
   - Track full change history with timestamps
   - Generate human-readable change summaries

3. ALERT SYSTEM:
   - Create alerts when changes detected
   - Multi-channel support (console, email placeholder, Slack placeholder)
   - Read/unread status tracking
   - Alert filtering by read status
   - Unread count queries
   - Alert history retention
   - User-specific alert isolation

4. BACKGROUND PROCESSING:
   - Periodic schema checking (configurable intervals)
   - Distributed job processing with Celery
   - Parallel table checking
   - Retry logic with exponential backoff
   - Circuit breaker pattern for failing connections
   - Error tracking and recovery
   - Job monitoring and logging
   - Graceful shutdown handling

5. AUTHENTICATION & SECURITY:
   - User registration with email validation
   - JWT token generation (access + refresh tokens)
   - Password hashing with bcrypt
   - Role-based access control (RBAC)
   - Token expiration management
   - Secure credential storage (encrypted at rest)
   - Rate limiting on API endpoints
   - CORS configuration
   - HTTPS enforcement (production)
   - Audit logging of all user actions

6. API DESIGN:
   - RESTful endpoints following OpenAPI standards
   - Proper HTTP status codes (200, 201, 204, 400, 401, 403, 404, 409, 500)
   - Consistent error responses with error codes
   - Pagination support with limit/offset
   - Filtering and search capabilities
   - Request/response validation with Pydantic
   - Request ID tracing for debugging
   - API versioning (/api/v1/)

7. DATABASE DESIGN:
   - 6 core models: User, DataSource, Table, SchemaSnapshot, SchemaChange, Alert
   - Foreign key relationships with cascade delete
   - Soft deletes support (deleted_at timestamp)
   - Audit table tracking all modifications
   - Proper indexing on frequently queried columns
   - Transaction isolation levels set appropriately
   - Connection pooling configuration

8. MONITORING & OBSERVABILITY:
   - Prometheus metrics for all endpoints
   - Request latency tracking (histogram)
   - Request count tracking (counter)
   - Database connection pool metrics
   - Scheduler execution time metrics
   - Error rate metrics
   - Health check endpoint with detailed diagnostics
   - Structured JSON logging with request IDs
   - Log filtering for sensitive data
   - Performance profiling hooks

9. RELIABILITY & ERROR HANDLING:
   - Retry logic with exponential backoff (max 3 attempts)
   - Circuit breaker for failing external services
   - Graceful degradation
   - Timeout handling (30s default for external APIs)
   - Transaction rollback on failure
   - Connection pool recovery
   - Dead letter queue for failed jobs
   - Error alerting for critical failures

10. TESTING:
    - Unit tests for all service functions
    - Integration tests for API endpoints
    - Database tests with test fixtures
    - Async test support
    - Mock external services
    - 80%+ code coverage target
    - Parameterized tests for edge cases
    - Load testing scenarios

11. FRONTEND FEATURES:
    - User authentication flows (register, login, logout)
    - Dashboard showing recent schema changes
    - Data source management (add, edit, delete, list)
    - Table registration and management
    - Schema capture interface
    - Change visualization with filtering
    - Alert notification center
    - Settings and preferences page
    - Real-time updates via WebSocket (optional)
    - Dark/light mode support
    - Mobile responsive design

12. DATA COMPLIANCE:
    - GDPR compliance (data export, right-to-be-forgotten)
    - Data retention policies (configurable)
    - Encryption at rest (Fernet)
    - Encryption in transit (HTTPS)
    - Audit logging
    - Data classification levels
    - Privacy policy compliance

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DATABASE SCHEMA (SQLAlchemy Models)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

User Model:
- id: UUID (primary key)
- email: String(255) unique, indexed
- password_hash: String(255) (bcrypt)
- is_active: Boolean (default: True)
- role: Enum (admin, user)
- created_at: DateTime (UTC)
- updated_at: DateTime (UTC)
- deleted_at: DateTime nullable (soft delete)
- Relationships: data_sources (one-to-many), alerts (one-to-many)

DataSource Model:
- id: UUID (primary key)
- user_id: UUID (foreign key to User, indexed)
- name: String(255) not null, indexed
- type: Enum (postgres, snowflake)
- connection_string: Text encrypted
- connection_params: JSON (for complex configs)
- is_active: Boolean (default: True)
- last_connected_at: DateTime nullable
- connection_status: Enum (connected, failed, testing)
- created_at: DateTime (UTC)
- updated_at: DateTime (UTC)
- deleted_at: DateTime nullable (soft delete)
- Relationships: tables (one-to-many), user (many-to-one)
- Indexes: (user_id, created_at), (name, user_id)

Table Model:
- id: UUID (primary key)
- data_source_id: UUID (foreign key, indexed)
- table_name: String(255) not null, indexed
- schema_name: String(255) nullable
- description: Text nullable
- is_active: Boolean (default: True)
- last_checked_at: DateTime nullable, indexed
- check_interval: Integer (seconds, default: 3600)
- created_at: DateTime (UTC)
- updated_at: DateTime (UTC)
- deleted_at: DateTime nullable (soft delete)
- Relationships: data_source (many-to-one), snapshots, changes
- Indexes: (data_source_id, table_name), (last_checked_at, is_active)

SchemaSnapshot Model:
- id: UUID (primary key)
- table_id: UUID (foreign key, indexed)
- schema_json: JSON (columns: {name: type, ...})
- column_count: Integer
- metadata: JSON (custom metadata)
- checksum: String (for deduplication)
- captured_at: DateTime (UTC), indexed
- created_at: DateTime (UTC)
- Relationships: table (many-to-one)
- Indexes: (table_id, captured_at), (captured_at)

SchemaChange Model:
- id: UUID (primary key)
- table_id: UUID (foreign key, indexed)
- change_type: Enum (added, removed, type_changed, nullable_changed)
- column_name: String(255), indexed
- old_value: String nullable
- new_value: String nullable
- old_nullable: Boolean nullable
- new_nullable: Boolean nullable
- impact_level: Enum (critical, high, medium, low)
- detected_at: DateTime (UTC), indexed
- created_at: DateTime (UTC)
- Relationships: table (many-to-one)
- Indexes: (table_id, detected_at), (impact_level, detected_at)

Alert Model:
- id: UUID (primary key)
- user_id: UUID (foreign key, indexed)
- schema_change_id: UUID (foreign key nullable)
- alert_type: Enum (schema_change, connection_error, job_failed)
- title: String(255)
- message: Text
- severity: Enum (info, warning, error, critical)
- is_read: Boolean (default: False)
- read_at: DateTime nullable
- sent_at: DateTime (UTC), indexed
- created_at: DateTime (UTC)
- Relationships: user (many-to-one), change (many-to-one)
- Indexes: (user_id, is_read), (user_id, sent_at), (is_read, sent_at)

AuditLog Model:
- id: UUID (primary key)
- user_id: UUID (foreign key, indexed)
- entity_type: String(100) indexed
- entity_id: UUID
- action: Enum (create, read, update, delete)
- old_values: JSON nullable
- new_values: JSON nullable
- ip_address: String(45)
- user_agent: String(500)
- status: Enum (success, failure)
- error_message: Text nullable
- timestamp: DateTime (UTC), indexed
- Indexes: (user_id, timestamp), (entity_type, entity_id)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
API ENDPOINTS SPECIFICATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

AUTHENTICATION ENDPOINTS:
POST /api/v1/auth/register
  Body: {email: string, password: string}
  Response: {id: uuid, email: string, created_at: datetime}
  Status: 201 Created
  Errors: 400 (invalid), 409 (exists)

POST /api/v1/auth/login
  Body: {email: string, password: string}
  Response: {access_token: string, refresh_token: string, user: object}
  Status: 200 OK
  Errors: 401 (invalid credentials)

POST /api/v1/auth/refresh
  Headers: {Authorization: Bearer refresh_token}
  Response: {access_token: string, expires_in: int}
  Status: 200 OK
  Errors: 401 (invalid token)

POST /api/v1/auth/logout
  Headers: {Authorization: Bearer token}
  Response: {message: string}
  Status: 200 OK

GET /api/v1/auth/me
  Headers: {Authorization: Bearer token}
  Response: {id: uuid, email: string, role: string}
  Status: 200 OK
  Errors: 401 (not authenticated)

DATA SOURCE ENDPOINTS:
POST /api/v1/datasources
  Headers: {Authorization: Bearer token}
  Body: {name: string, type: string, connection_string: string}
  Response: {id: uuid, name: string, type: string, created_at: datetime}
  Status: 201 Created
  Errors: 400 (invalid), 401 (not authenticated)

GET /api/v1/datasources
  Headers: {Authorization: Bearer token}
  Query: {page: int=1, limit: int=50, search: string}
  Response: {items: array, total: int, page: int}
  Status: 200 OK
  Errors: 401 (not authenticated)

GET /api/v1/datasources/{datasource_id}
  Headers: {Authorization: Bearer token}
  Response: {id: uuid, name: string, type: string, ...}
  Status: 200 OK
  Errors: 401 (not authenticated), 404 (not found)

PUT /api/v1/datasources/{datasource_id}
  Headers: {Authorization: Bearer token}
  Body: {name: string, connection_string: string}
  Response: {id: uuid, name: string, updated_at: datetime}
  Status: 200 OK
  Errors: 401, 404, 409 (conflict)

DELETE /api/v1/datasources/{datasource_id}
  Headers: {Authorization: Bearer token}
  Response: {message: string}
  Status: 204 No Content
  Errors: 401, 404

POST /api/v1/datasources/{datasource_id}/test
  Headers: {Authorization: Bearer token}
  Response: {status: string, message: string}
  Status: 200 OK
  Errors: 400 (connection failed)

TABLE ENDPOINTS:
POST /api/v1/tables
  Headers: {Authorization: Bearer token}
  Body: {data_source_id: uuid, table_name: string}
  Response: {id: uuid, table_name: string, created_at: datetime}
  Status: 201 Created
  Errors: 400, 401, 404, 409

GET /api/v1/tables
  Headers: {Authorization: Bearer token}
  Query: {data_source_id: uuid, page: int, limit: int}
  Response: {items: array, total: int}
  Status: 200 OK
  Errors: 401

GET /api/v1/tables/{table_id}
  Headers: {Authorization: Bearer token}
  Response: {id: uuid, table_name: string, ...}
  Status: 200 OK
  Errors: 401, 404

PUT /api/v1/tables/{table_id}
  Headers: {Authorization: Bearer token}
  Body: {table_name: string, check_interval: int}
  Response: {id: uuid, updated_at: datetime}
  Status: 200 OK
  Errors: 401, 404

DELETE /api/v1/tables/{table_id}
  Headers: {Authorization: Bearer token}
  Response: {message: string}
  Status: 204 No Content
  Errors: 401, 404

SCHEMA ENDPOINTS:
POST /api/v1/schema/capture
  Headers: {Authorization: Bearer token}
  Body: {table_id: uuid}
  Response: {id: uuid, schema_json: object, captured_at: datetime}
  Status: 201 Created
  Errors: 400, 401, 404

POST /api/v1/schema/capture-bulk
  Headers: {Authorization: Bearer token}
  Body: {data_source_id: uuid}
  Response: {total: int, successful: int, failed: int, errors: array}
  Status: 200 OK
  Errors: 400, 401, 404

GET /api/v1/schema/{table_id}
  Headers: {Authorization: Bearer token}
  Query: {limit: int=10, offset: int=0}
  Response: {items: array, total: int}
  Status: 200 OK
  Errors: 401, 404

GET /api/v1/schema/{table_id}/latest
  Headers: {Authorization: Bearer token}
  Response: {id: uuid, schema_json: object, captured_at: datetime}
  Status: 200 OK
  Errors: 401, 404

GET /api/v1/schema/{table_id}/compare
  Headers: {Authorization: Bearer token}
  Query: {snapshot_id_old: uuid, snapshot_id_new: uuid}
  Response: {changes: array, summary: object}
  Status: 200 OK
  Errors: 401, 404

CHANGE ENDPOINTS:
GET /api/v1/changes
  Headers: {Authorization: Bearer token}
  Query: {page: int, limit: int, hours: int=24, change_type: string}
  Response: {items: array, total: int}
  Status: 200 OK
  Errors: 401

GET /api/v1/changes/table/{table_id}
  Headers: {Authorization: Bearer token}
  Query: {page: int, limit: int, hours: int}
  Response: {items: array, total: int}
  Status: 200 OK
  Errors: 401, 404

GET /api/v1/changes/table/{table_id}/summary
  Headers: {Authorization: Bearer token}
  Query: {hours: int=24}
  Response: {table_name: string, changes: array, summary: {added: int, removed: int, ...}}
  Status: 200 OK
  Errors: 401, 404

GET /api/v1/changes/recent
  Headers: {Authorization: Bearer token}
  Query: {hours: int=24, limit: int=50}
  Response: {items: array}
  Status: 200 OK
  Errors: 401

ALERT ENDPOINTS:
GET /api/v1/alerts
  Headers: {Authorization: Bearer token}
  Query: {page: int, limit: int, is_read: string}
  Response: {items: array, total: int, unread_count: int}
  Status: 200 OK
  Errors: 401

GET /api/v1/alerts/unread-count
  Headers: {Authorization: Bearer token}
  Response: {unread_count: int}
  Status: 200 OK
  Errors: 401

PUT /api/v1/alerts/{alert_id}
  Headers: {Authorization: Bearer token}
  Body: {is_read: boolean}
  Response: {id: uuid, is_read: boolean}
  Status: 200 OK
  Errors: 401, 404

PUT /api/v1/alerts/mark-all-read
  Headers: {Authorization: Bearer token}
  Response: {updated_count: int}
  Status: 200 OK
  Errors: 401

DELETE /api/v1/alerts/{alert_id}
  Headers: {Authorization: Bearer token}
  Response: {message: string}
  Status: 204 No Content
  Errors: 401, 404

HEALTH ENDPOINTS:
GET /health
  Response: {status: string, version: string, timestamp: datetime}
  Status: 200 OK

GET /health/detailed
  Response: {status: string, components: {database: string, redis: string, ...}}
  Status: 200 OK

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SERVICE LAYER SPECIFICATIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

DatabaseConnector (Abstract):
  - connect() -> Connection
  - disconnect() -> None
  - fetch_schema(table_name: str) -> Dict[str, str]
  - test_connection() -> bool

PostgreSQLConnector(DatabaseConnector):
  - Uses asyncpg for async connections
  - Connection pooling (min_size=10, max_size=20)
  - Timeout: 30 seconds
  - Queries information_schema.columns
  - Normalizes PostgreSQL types
  - Handles schema-qualified tables (schema.table)
  - Error handling for connection, timeout, permission errors

SnowflakeConnector(DatabaseConnector):
  - Uses snowflake-connector-python
  - Supports account/user/password auth
  - Supports key-pair authentication
  - Handles warehouse and role specification
  - Queries INFORMATION_SCHEMA.COLUMNS
  - Normalizes Snowflake types
  - Case-insensitive table names
  - Error handling and retry logic

SchemaComparator:
  - compare_schemas(old_schema: Dict, new_schema: Dict) -> List[Dict]
  - Detects: added, removed, type_changed, nullable_changed
  - normalize_type(db_type: str) -> str (handles type aliases)
  - generate_change_message(table: Table, changes: List[Dict]) -> str
  - get_impact_level(change: Dict) -> str (critical/high/medium/low)
  - dedup_changes(changes: List[Dict]) -> List[Dict]

AuthService:
  - register_user(email: str, password: str) -> User
  - authenticate(email: str, password: str) -> User
  - create_access_token(user_id: UUID, expires_delta: timedelta) -> str
  - create_refresh_token(user_id: UUID) -> str
  - verify_token(token: str) -> Dict
  - hash_password(password: str) -> str
  - verify_password(password: str, hash: str) -> bool

EncryptionService:
  - encrypt_string(plaintext: str) -> str
  - decrypt_string(ciphertext: str) -> str
  - Uses Fernet (symmetric encryption)
  - Key from environment variable
  - Key rotation support

CacheService:
  - Using Redis for caching
  - get(key: str) -> Any
  - set(key: str, value: Any, ttl: int=3600) -> None
  - delete(key: str) -> None
  - clear_pattern(pattern: str) -> int
  - Cache keys: schema:{table_id}, user:{user_id}, datasource:{ds_id}

SchedulerService:
  - Using Celery + Redis
  - check_all_schemas() periodic task (configurable interval)
  - check_table_schema(table_id: UUID) per-table task
  - Parallel execution of multiple tables
  - Retry on failure: 3 attempts, exponential backoff
  - Circuit breaker: disable after 5 consecutive failures
  - Alert on failure with error details

AlertService:
  - create_alert(user_id: UUID, title: str, message: str, severity: str) -> Alert
  - get_user_alerts(user_id: UUID, is_read: bool) -> List[Alert]
  - mark_as_read(alert_id: UUID) -> Alert
  - mark_all_as_read(user_id: UUID) -> int
  - get_unread_count(user_id: UUID) -> int
  - send_notifications (email/Slack placeholders)

AuditService:
  - log_action(user_id: UUID, entity_type: str, action: str, ...) -> AuditLog
  - get_audit_trail(entity_id: UUID) -> List[AuditLog]
  - get_user_activity(user_id: UUID, hours: int) -> List[AuditLog]

MetricsService:
  - Using Prometheus
  - Track: request count, latency, error rate, db connections, job execution
  - Expose at /metrics endpoint
  - Scrape interval: 15 seconds

LoggingService:
  - JSON formatted logs with timestamp, level, message, request_id
  - Separate log files for app, error, access
  - Log rotation: daily, keep 30 days
  - Filter sensitive data (passwords, tokens, credentials)
  - Request ID correlation across logs

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MIDDLEWARE & INTERCEPTORS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

AuthMiddleware:
  - Extract and verify JWT from Authorization header
  - Pass user_id to request context
  - Return 401 if missing/invalid
  - Support Bearer token format only

RequestIDMiddleware:
  - Generate unique request ID (UUID)
  - Add to context (contextvars)
  - Include in all logs
  - Return in response headers (X-Request-ID)

LoggingMiddleware:
  - Log all requests: method, path, query params, user_id
  - Log all responses: status code, duration
  - Log errors with full traceback
  - Exclude health check endpoints
  - Filter sensitive query parameters

MetricsMiddleware:
  - Record request count by endpoint/method/status
  - Record request latency histogram
  - Record error rate by endpoint
  - Record database query count per request

ErrorHandlingMiddleware:
  - Catch all exceptions
  - Return standardized error response: {error: {code: str, message: str}}
  - Log error with context (user_id, request_id)
  - 500 errors: don't expose internals, generic message
  - 4xx errors: return specific error code

RateLimitMiddleware:
  - Using Redis
  - Default: 100 requests per minute per user
  - Endpoints: 10 requests per minute
  - Registration/Login: 5 attempts per 15 minutes
  - Return 429 Too Many Requests
  - Include Retry-After header

CORSMiddleware:
  - Allow origins: localhost:3000, yourapi.com, yourdomain.com
  - Methods: GET, POST, PUT, DELETE, OPTIONS
  - Headers: Content-Type, Authorization
  - Credentials: true
  - Max age: 3600

CompressionMiddleware:
  - gzip compression for responses > 1KB
  - Exclude: images, compressed formats

SecurityHeadersMiddleware:
  - X-Content-Type-Options: nosniff
  - X-Frame-Options: DENY
  - X-XSS-Protection: 1; mode=block
  - Strict-Transport-Security: max-age=31536000

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ERROR HANDLING STRATEGY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Custom Exception Classes:
- SchemaDetectionException (base)
- AuthenticationError (401)
- AuthorizationError (403)
- ResourceNotFoundError (404)
- ResourceConflictError (409)
- ValidationError (400)
- ExternalServiceError (503, for database timeouts)
- DatabaseError (500)
- RateLimitError (429)

Error Response Format:
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested table could not be found.",
    "details": {...}
  },
  "request_id": "uuid",
  "timestamp": "2024-01-01T00:00:00Z"
}

Retry Strategy:
- Network errors: exponential backoff (1s, 2s, 4s, 8s)
- Database errors: exponential backoff with max 30s
- External APIs: circuit breaker after 5 failures
- Don't retry: authentication, authorization, validation errors

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TESTING SPECIFICATIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Unit Tests (tests/unit/):
- test_schema_comparator.py: 15+ test cases
- test_auth_service.py: 12+ test cases
- test_encryption_service.py: 8+ test cases
- test_database_connectors.py: 20+ test cases
- Coverage target: 80%+
- Use pytest fixtures for mocking

Integration Tests (tests/integration/):
- test_auth_flow.py: register → login → token refresh → logout
- test_datasource_flow.py: create → update → test → delete
- test_schema_flow.py: capture → compare → detect changes
- test_alert_system.py: create → filter → mark read
- Use in-memory SQLite for tests
- Use Redis mock or local Redis for cache tests

API Tests (tests/api/):
- Test all 28 endpoints
- Test error cases (400, 401, 403, 404, 409)
- Test pagination
- Test filtering
- Test authentication/authorization

Performance Tests (tests/performance/):
- Load test: 1000 concurrent users
- Schema comparison: 10,000 columns
- Scheduler: 5000 tables
- API latency: p95 < 500ms, p99 < 1000ms

Test Data:
- Use factories (factory_boy) for test data
- Fixtures for common setups
- Sample schemas for different database types

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DEPLOYMENT SPECIFICATIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Docker:
- Base image: python:3.11-slim
- Multi-stage build for production
- Health check: curl /health
- Non-root user (appuser)
- Proper signal handling (SIGTERM)
- Resource limits: 512MB RAM, 0.5 CPU

Docker Compose:
- PostgreSQL 15
- Redis 7
- API service (uvicorn)
- Celery worker
- Celery beat scheduler

Kubernetes:
- Deployment with 3 replicas
- Service for load balancing
- ConfigMap for configuration
- Secret for sensitive data
- StatefulSet for PostgreSQL (if needed)
- Liveness probe: /health
- Readiness probe: /health/detailed
- Resource requests/limits

Environment Configuration:
- Environment variables for all config
- Secrets management (AWS Secrets Manager, Vault)
- Different configs for dev/staging/production
- Database URL, Redis URL, JWT secret, etc.

Migration Strategy:
- Use Alembic for schema migrations
- Auto-migration on startup
- Rollback capability
- Test migrations locally first

Backup Strategy:
- Daily database backups to S3
- Backup retention: 30 days
- Test restore procedures monthly
- Point-in-time recovery capability

Monitoring & Alerting:
- Prometheus for metrics
- Grafana for dashboards
- PagerDuty for alerts
- Alert conditions: error rate > 5%, latency p95 > 1000ms
- Alert on scheduler failures

Logging:
- Structured JSON logs to CloudWatch/Datadog
- Log retention: 30 days
- Searchable by request_id, user_id
- Error logs separate from access logs

CI/CD Pipeline (GitHub Actions):
- Trigger on: push to main, pull requests
- Steps:
  1. Lint (black, flake8, isort)
  2. Type check (mypy)
  3. Unit tests (pytest with coverage)
  4. Integration tests
  5. Build Docker image
  6. Push to registry
  7. Deploy to staging (automatic)
  8. Deploy to production (manual approval)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FRONTEND SPECIFICATIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Project Structure:
app/
  layout.tsx - Root layout with navbar
  page.tsx - Home page with marketing copy
  (auth)/
    login/page.tsx - Login form
    register/page.tsx - Registration form
  (dashboard)/
    layout.tsx - Dashboard layout with sidebar
    page.tsx - Dashboard home/overview
    datasources/
      page.tsx - List data sources
      [id]/page.tsx - Edit data source
      new/page.tsx - Create data source
    tables/
      page.tsx - List tables
      [id]/page.tsx - Table details
      new/page.tsx - Register table
    schemas/
      page.tsx - Schema snapshots
      [id]/page.tsx - Schema history
    changes/
      page.tsx - All changes with filters
      [id]/page.tsx - Change details
    alerts/
      page.tsx - Alert center
    settings/
      page.tsx - User settings

Components:
- AuthForm.tsx - Login/register shared component
- DataSourceForm.tsx - Add/edit data source
- DataSourceList.tsx - List with filters and pagination
- TableForm.tsx - Register table form
- TableList.tsx - List tables with bulk actions
- SchemaViewer.tsx - Display schema as tree/table
- SchemaComparator.tsx - Visual diff of schemas
- ChangeLog.tsx - Timeline of changes
- ChangeFilter.tsx - Filter changes by type, date, etc.
- AlertCenter.tsx - Notification inbox
- NavBar.tsx - Top navigation
- Sidebar.tsx - Dashboard sidebar
- LoadingSpinner.tsx - Loading states
- ErrorBoundary.tsx - Error handling
- Modal.tsx - Generic modal component
- Button.tsx - Button component library
- Card.tsx - Card wrapper
- Table.tsx - Data table with sorting/pagination

State Management (Zustand):
- authStore: current user, tokens, auth status
- dataSourceStore: list of data sources, selected
- tableStore: list of tables, selected
- schemaStore: current schema, history
- changeStore: list of changes, filters
- alertStore: list of alerts, unread count
- uiStore: theme, sidebar state, notifications

API Client (axios):
- Base URL from environment
- Automatic JWT token handling
- Request/response interceptors
- Retry logic for failed requests
- Timeout: 30 seconds
- Error handling with user-friendly messages

Features:
- User authentication (login, register, logout)
- Dashboard overview with recent changes
- Data source management (CRUD)
- Table registration and management
- Schema visualization and comparison
- Change tracking with filters
- Alert notification center
- Settings and preferences
- Dark/light theme toggle
- Mobile responsive
- Real-time updates via WebSocket (optional)
- Export data to CSV/JSON
- Search and filtering

Performance Optimization:
- Code splitting by route
- Image optimization
- Lazy loading of components
- Memoization of expensive components
- CSS-in-JS optimization
- Bundle size monitoring

Accessibility:
- WCAG 2.1 AA compliance
- Semantic HTML
- Keyboard navigation
- ARIA labels
- Color contrast ratios

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONFIGURATION & SECRETS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Environment Variables:

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/schema_detection
DATABASE_ECHO=false
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=40
DATABASE_POOL_RECYCLE=3600

# Redis
REDIS_URL=redis://localhost:6379/0
REDIS_TIMEOUT=30

# Scheduler
SCHEDULER_ENABLED=true
SCHEDULER_INTERVAL=3600  # seconds
SCHEDULER_MAX_WORKERS=10

# Security
SECRET_KEY=your-secret-key-min-32-chars
ENCRYPTION_KEY=your-fernet-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
BCRYPT_ROUNDS=12

# API
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_PERIOD=60

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/app/app.log
LOG_RETENTION_DAYS=30

# Monitoring
METRICS_ENABLED=true
METRICS_PORT=8001
PROMETHEUS_SCRAPE_INTERVAL=15

# Connectors
POSTGRES_TIMEOUT=30
SNOWFLAKE_TIMEOUT=60

# Notifications (placeholders for future)
EMAIL_ENABLED=false
SLACK_ENABLED=false
SLACK_WEBHOOK_URL=

# Feature Flags
FEATURE_WEBSOCKET=false
FEATURE_DATA_EXPORT=true
FEATURE_AUDIT_LOG=true

# Cloud Storage (for backups, exports)
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=us-east-1
S3_BUCKET_NAME=schema-detection-backups

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
IMPLEMENTATION ORDER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Phase 1: Foundation (Week 1)
1. Project structure setup
2. Database connection (PostgreSQL + SQLAlchemy)
3. Environment configuration
4. Logging setup (JSON formatted)
5. Health check endpoint
6. Error handling framework

Phase 2: Authentication & Core Models (Week 1-2)
1. User model and auth service
2. JWT token generation/verification
3. Password hashing (bcrypt)
4. Auth endpoints (register, login, refresh, logout)
5. Auth middleware
6. DataSource model
7. Table model

Phase 3: Database Connectors (Week 2)
1. PostgreSQL connector
2. Snowflake connector
3. Schema fetching logic
4. Connection testing
5. Error handling and timeouts
6. Connection caching/pooling

Phase 4: Schema Management (Week 2-3)
1. SchemaSnapshot model
2. SchemaChange model
3. Schema comparator service
4. Change detection logic
5. Change type normalization
6. Schema capture endpoints
7. Schema comparison endpoints

Phase 5: Alert System (Week 3)
1. Alert model
2. Alert service
3. Alert creation logic
4. Alert filtering/retrieval
5. Alert endpoints
6. Read/unread tracking

Phase 6: Scheduler & Background Jobs (Week 3-4)
1. Celery configuration
2. Redis configuration
3. Periodic schema check task
4. Per-table check task
5. Retry logic
6. Circuit breaker
7. Error alerting
8. Job monitoring

Phase 7: API Routes Completion (Week 4)
1. Data source routes (CRUD)
2. Table routes (CRUD)
3. Schema routes (all endpoints)
4. Change routes (all endpoints)
5. Alert routes (all endpoints)
6. Middleware integration
7. Request validation

Phase 8: Frontend Setup (Week 5)
1. Next.js project structure
2. Authentication pages
3. Dashboard layout
4. Data source management
5. Table management
6. Schema viewer
7. Change log viewer
8. Alert center

Phase 9: Security Hardening (Week 5-6)
1. Connection string encryption
2. Rate limiting
3. Input validation
4. SQL injection prevention (SQLAlchemy)
5. CORS configuration
6. HTTPS setup
7. Security headers
8. Audit logging

Phase 10: Testing & Optimization (Week 6-7)
1. Unit tests
2. Integration tests
3. API tests
4. Performance optimization
5. Database indexing
6. Query optimization
7. Caching implementation

Phase 11: Deployment (Week 7-8)
1. Docker setup
2. Docker Compose
3. Kubernetes manifests
4. CI/CD pipeline
5. Monitoring setup
6. Logging aggregation
7. Backup automation

Phase 12: Polish & Launch (Week 8)
1. Error message improvements
2. UI/UX refinement
3. Documentation
4. Load testing
5. Security audit
6. Production readiness review
7. Launch!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUALITY STANDARDS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Code Quality:
- Python: PEP 8 (enforced with black, flake8)
- Type hints: 100% of functions
- Docstrings: Google style for all public functions
- Line length: 88 characters (black default)
- Import sorting: isort
- Complexity: max cyclomatic complexity 10

Testing:
- Coverage: minimum 80%
- All endpoints tested
- All error cases tested
- Async tests properly configured
- Performance tests for critical paths

Documentation:
- README with quick start
- API documentation (OpenAPI/Swagger)
- Code comments for complex logic
- Architecture decision records (ADRs)
- Database schema documentation
- Deployment guide
- Troubleshooting guide

Performance:
- API response time: < 500ms p95
- Schema comparison: < 1s for 10,000 columns
- Concurrent users: 1000+
- Database queries: < 100ms p95
- Cache hit rate: > 80%

Reliability:
- Error recovery: 3 retries with exponential backoff
- Database failover: connection pooling
- Data consistency: ACID transactions
- No data loss: proper error handling
- Graceful degradation: fall back to safe defaults

Security:
- All passwords hashed (bcrypt)
- All credentials encrypted (Fernet)
- JWT tokens with expiration
- Rate limiting enabled
- HTTPS in production
- SQL injection prevention
- XSS prevention
- CSRF protection
- Audit logging

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BUILD THIS SYSTEM WITH THE FOLLOWING PRIORITIES:

1. START WITH: Core models, database, authentication
2. THEN: Database connectors (PostgreSQL + Snowflake)
3. THEN: Schema comparison and change detection logic
4. THEN: API routes (all CRUD operations)
5. THEN: Background scheduler
6. THEN: Alert system
7. THEN: Frontend
8. THEN: Security hardening
9. THEN: Testing
10. FINALLY: Deployment and monitoring

FOR EACH FILE, GENERATE:
- Complete, production-ready code
- Type hints for all functions
- Docstrings explaining purpose
- Error handling
- Logging statements
- Examples in docstrings
- Follow patterns already established

ENSURE:
- No hardcoded values (use environment variables)
- No passwords or secrets in code
- Proper async/await usage where applicable
- Database connection pooling
- Proper transaction handling
- No N+1 queries
- Proper resource cleanup
- Comprehensive error handling
- Clear separation of concerns
- DRY (Don't Repeat Yourself)
- SOLID principles
"""

# ============================================================================
# COPILOT PROMPTS FOR SPECIFIC FILES
# ============================================================================

# ============================================================================
# COPILOT PROMPT 1: Generate database.py
# ============================================================================

"""
Generate the app/db/database.py file with the following requirements:

1. SQLAlchemy 2.0+ setup with:
   - PostgreSQL async connection using asyncpg
   - Connection pooling: min_size=10, max_size=20
   - Pool recycling every 3600 seconds
   - Connection timeout: 30 seconds
   - Application name in connection string
   - Health check (pool_pre_ping=True)

2. Session management:
   - AsyncSession factory
   - Dependency injection for FastAPI (get_db)
   - Proper cleanup with try/finally
   - Expire on commit disabled for async operations

3. Declarative base:
   - Base for all models
   - Proper configuration for async

4. Database initialization:
   - init_db() function to create all tables
   - Handle existing tables gracefully

5. Include docstrings explaining each component

Generate complete, production-ready code with:
- Type hints for all functions
- Error handling
- Proper async context management
- Environmental variable configuration
- Logging for connection events
"""

# ============================================================================
# COPILOT PROMPT 2: Generate models.py
# ============================================================================

"""
Generate the app/db/models.py file with SQLAlchemy 2.0 ORM models:

MODELS TO CREATE:

1. User Model:
   - UUID primary key
   - email (unique, indexed)
   - password_hash (not nullable)
   - is_active (boolean, default True)
   - role enum (admin, user)
   - created_at, updated_at (UTC timestamps)
   - deleted_at (soft delete)
   - Relationships: data_sources (one-to-many), alerts (one-to-many)
   - Indexes: (email), (created_at)

2. DataSource Model:
   - UUID primary key
   - user_id (FK to User, indexed)
   - name (unique per user)
   - type enum (postgres, snowflake)
   - connection_string (encrypted)
   - connection_params JSON
   - is_active boolean
   - last_connected_at nullable
   - connection_status enum
   - created_at, updated_at, deleted_at
   - Relationships: tables (one-to-many), user (many-to-one)
   - Indexes: (user_id, created_at), (user_id, is_active)

3. Table Model:
   - UUID primary key
   - data_source_id (FK, indexed)
   - table_name
   - schema_name nullable
   - description nullable
   - is_active boolean
   - last_checked_at nullable
   - check_interval integer (seconds)
   - created_at, updated_at, deleted_at
   - Relationships: data_source (many-to-one), snapshots, changes
   - Indexes: (data_source_id, table_name), (last_checked_at, is_active)

4. SchemaSnapshot Model:
   - UUID primary key
   - table_id (FK, indexed)
   - schema_json (JSON columns dict)
   - column_count integer
   - metadata JSON
   - checksum string
   - captured_at (UTC, indexed)
   - created_at
   - Indexes: (table_id, captured_at), (captured_at)

5. SchemaChange Model:
   - UUID primary key
   - table_id (FK, indexed)
   - change_type enum (added, removed, type_changed, nullable_changed)
   - column_name (indexed)
   - old_value, new_value nullable
   - old_nullable, new_nullable boolean nullable
   - impact_level enum (critical, high, medium, low)
   - detected_at (UTC, indexed)
   - created_at
   - Relationships: table (many-to-one)
   - Indexes: (table_id, detected_at), (impact_level, detected_at)

6. Alert Model:
   - UUID primary key
   - user_id (FK, indexed)
   - schema_change_id (FK nullable)
   - alert_type enum (schema_change, connection_error, job_failed)
   - title, message (text)
   - severity enum (info, warning, error, critical)
   - is_read boolean (default False)
   - read_at nullable
   - sent_at (UTC, indexed)
   - created_at
   - Relationships: user (many-to-one), change (many-to-one)
   - Indexes: (user_id, is_read), (user_id, sent_at), (is_read, sent_at)

7. AuditLog Model:
   - UUID primary key
   - user_id (FK, indexed)
   - entity_type string
   - entity_id UUID
   - action enum (create, read, update, delete)
   - old_values, new_values JSON nullable
   - ip_address, user_agent
   - status enum (success, failure)
   - error_message nullable
   - timestamp (UTC, indexed)
   - Indexes: (user_id, timestamp), (entity_type, entity_id)

REQUIREMENTS:
- Use UUID as primary key for all models
- Proper foreign key relationships with cascade delete
- Soft delete support (deleted_at column)
- Timestamps in UTC (use func.now() for database-side defaults)
- Proper column indexes for query performance
- Enum types for categorical fields
- Docstrings for all models
- __repr__ methods for debugging
- Proper relationship definitions with back_populates
"""

# ============================================================================
# COPILOT PROMPT 3: Generate schemas.py (Pydantic)
# ============================================================================

"""
Generate the app/schemas.py file with Pydantic schemas for all endpoints:

REQUEST/RESPONSE MODELS:

Auth Schemas:
- UserRegister: email (EmailStr), password (str, min 8)
- UserLogin: email, password
- TokenResponse: access_token, refresh_token, token_type, expires_in
- UserResponse: id (UUID), email, role, created_at, is_active

DataSource Schemas:
- DataSourceCreate: name, type (Literal["postgres", "snowflake"]), connection_string
- DataSourceUpdate: name (optional), connection_string (optional), is_active (optional)
- DataSourceResponse: id, user_id, name, type, is_active, last_connected_at, created_at
- DataSourceList: items (List[DataSourceResponse]), total, page

Table Schemas:
- TableCreate: data_source_id (UUID), table_name
- TableUpdate: table_name (optional), check_interval (optional), description (optional)
- TableResponse: id, data_source_id, table_name, schema_name, is_active, last_checked_at
- TableList: items, total, page

Schema Schemas:
- ColumnInfo: name, data_type, is_nullable (optional)
- SchemaInfo: columns (Dict[str, str])
- SchemaSnapshotResponse: id, table_id, schema_json, column_count, captured_at
- SnapshotCompareResponse: old_snapshot, new_snapshot, changes

Change Schemas:
- ChangeType: Literal["added", "removed", "type_changed", "nullable_changed"]
- ImpactLevel: Literal["critical", "high", "medium", "low"]
- SchemaChangeResponse: id, table_id, change_type, column_name, old_value, new_value, impact_level, detected_at
- ChangeSummary: table_name, total_changes, changes (List[SchemaChangeResponse]), summary (dict with counts)
- ChangeFilter: table_id (optional), change_type (optional), impact_level (optional), hours (optional)

Alert Schemas:
- AlertType: Literal["schema_change", "connection_error", "job_failed"]
- AlertSeverity: Literal["info", "warning", "error", "critical"]
- AlertResponse: id, user_id, alert_type, title, message, severity, is_read, sent_at
- AlertUpdate: is_read
- AlertList: items, total, unread_count

Pagination:
- PaginatedResponse: Generic[T] with items, total, page, page_size, has_next

Error Schemas:
- ErrorDetail: code (str), message (str), details (optional dict)
- ErrorResponse: error (ErrorDetail), request_id, timestamp

REQUIREMENTS:
- Use EmailStr for email validation
- Use UUID for UUID fields
- Use datetime for timestamps
- Use Optional for nullable fields
- Add validators where needed (password strength, etc.)
- Include example values in docstrings
- config: from_attributes = True for ORM compatibility
- Custom error messages
- Proper type hints throughout
"""

# ============================================================================
# COPILOT PROMPT 4: Generate auth service
# ============================================================================

"""
Generate the app/services/auth_service.py file:

Create AuthService class with the following methods:

1. register_user(email: str, password: str) -> User:
   - Validate email format
   - Validate password (min 8 chars, complex)
   - Hash password with bcrypt (12 rounds)
   - Check if user already exists
   - Create and return new user
   - Raise appropriate exceptions

2. authenticate(email: str, password: str) -> User:
   - Find user by email
   - Verify password hash
   - Check if user is active
   - Return user or raise AuthenticationError

3. create_access_token(user_id: UUID, expires_delta: timedelta = None) -> str:
   - Generate JWT token
   - Include user_id as subject
   - Set expiration (default 30 minutes)
   - Use HS256 algorithm
   - Return encoded token

4. create_refresh_token(user_id: UUID) -> str:
   - Generate refresh JWT token
   - Set expiration (default 7 days)
   - Return encoded token

5. verify_token(token: str) -> Dict:
   - Decode JWT token
   - Verify signature and expiration
   - Extract payload
   - Raise exception if invalid
   - Return payload dict

6. refresh_access_token(refresh_token: str) -> str:
   - Verify refresh token
   - Create new access token
   - Return new access token

7. hash_password(password: str) -> str:
   - Use bcrypt with 12 rounds
   - Return hash

8. verify_password(password: str, hash: str) -> bool:
   - Verify password against hash
   - Return boolean

Configuration:
- SECRET_KEY from environment
- JWT_ALGORITHM = "HS256"
- ACCESS_TOKEN_EXPIRE_MINUTES = 30
- REFRESH_TOKEN_EXPIRE_DAYS = 7
- BCRYPT_ROUNDS = 12

Requirements:
- Type hints for all functions
- Proper error handling
- Logging for auth events
- Docstrings with examples
- No hardcoded values
- Use datetime.utcnow() for timezone-aware times
"""

# ============================================================================
# COPILOT PROMPT 5: Generate database connectors
# ============================================================================

"""
Generate the app/services/db_connectors.py file:

Create three classes:

1. PostgreSQLConnector:
   async def connect() -> Connection:
   - Use asyncpg for async connections
   - Connection pooling
   - Timeout 30 seconds
   
   async def disconnect() -> None:
   - Properly close pool
   
   async def fetch_schema(table_name: str) -> Dict[str, str]:
   - Query information_schema.columns
   - Handle schema-qualified tables (schema.table)
   - Return {"columns": {"column_name": "data_type"}}
   - Handle errors: table not found, permission denied
   
   async def test_connection() -> bool:
   - Run simple SELECT 1 query
   - Return True if successful
   - Handle all errors gracefully

2. SnowflakeConnector:
   def connect() -> Connection:
   - Use snowflake-connector-python
   - Support account/user/password auth
   - Support key-pair auth (optional)
   
   def disconnect() -> None:
   - Close connection
   
   def fetch_schema(table_name: str) -> Dict[str, str]:
   - Query INFORMATION_SCHEMA.COLUMNS
   - Handle case-insensitive table names
   - Parse schema.table notation
   - Return same format as PostgreSQL
   
   def test_connection() -> bool:
   - Run simple SELECT 1 query

3. SchemaConnectorFactory:
   @classmethod
   get_connector(db_type: str) -> Type[DatabaseConnector]:
   - Return appropriate connector class
   - Support: postgres, snowflake
   - Raise ValueError for unsupported types
   
   @classmethod
   async def fetch_schema(db_type: str, connection_string: str, table_name: str) -> Dict:
   - Instantiate appropriate connector
   - Fetch and return schema
   - Handle all errors

REQUIREMENTS:
- Abstract base class with interface
- Type hints everywhere
- Comprehensive error handling
- Connection timeout handling
- Type normalization (handle varchar vs character varying)
- Logging for all operations
- Docstrings with examples
- Test connection capability
- Support for complex connection strings
"""

# ============================================================================
# COPILOT PROMPT 6: Generate schema comparator
# ============================================================================

"""
Generate the app/services/schema_comparator.py file:

Create SchemaComparator class with static methods:

1. compare_schemas(old_schema: Dict, new_schema: Dict) -> List[Dict]:
   - Compare old vs new schema
   - Detect added columns
   - Detect removed columns
   - Detect type changes
   - Return list of change dicts with keys:
     {change_type, column_name, old_value, new_value, old_nullable, new_nullable}
   - Handle None for initial snapshot

2. detect_type_change(old_type: str, new_type: str) -> bool:
   - Normalize types
   - Compare normalized versions
   - Return True if different

3. normalize_type(db_type: str) -> str:
   - Handle PostgreSQL type aliases:
     character varying -> varchar
     int -> integer
     text -> varchar
     float -> numeric
   - Handle Snowflake types
   - Handle nullable variations
   - Return normalized type

4. get_change_impact_level(change: Dict) -> str:
   - Assess impact of change
   - Return: critical, high, medium, low
   - Rules:
     - Type narrowing: critical
     - Column removal: critical
     - Nullable change: medium
     - Type expansion: low
     - New column: low

5. generate_change_message(table_name: str, changes: List[Dict]) -> str:
   - Create human-readable message
   - Format: "Schema changes in table_name:\n  + Added column: name (type)\n..."
   - Handle all change types

6. dedup_changes(changes: List[Dict]) -> List[Dict]:
   - Remove duplicate changes (same column, same operation)
   - Keep latest timestamp

REQUIREMENTS:
- Type hints for all
- Comprehensive type alias handling
- Docstrings with examples
- Handle edge cases (None columns, empty schemas)
- Logging for all comparisons
- No external dependencies beyond standard library
"""

# ============================================================================
# COPILOT PROMPT 7: Generate auth routes
# ============================================================================

"""
Generate the app/routes/auth.py file with FastAPI routes:

Create router with following endpoints:

1. POST /api/v1/auth/register
   - Input: UserRegister (email, password)
   - Output: UserResponse
   - Status: 201
   - Error handling: 400 (invalid), 409 (exists)
   - Hash password, create user
   - Log action

2. POST /api/v1/auth/login
   - Input: UserLogin
   - Output: TokenResponse (access_token, refresh_token)
   - Status: 200
   - Error handling: 401 (invalid credentials)
   - Authenticate user, generate tokens
   - Log successful login, log failed attempts
   - Rate limit to 5 attempts per 15 minutes

3. POST /api/v1/auth/refresh
   - Header: Authorization (Bearer refresh_token)
   - Output: {access_token, expires_in}
   - Status: 200
   - Error: 401 (invalid token)
   - Verify refresh token, return new access token

4. POST /api/v1/auth/logout
   - Header: Authorization (Bearer token)
   - Output: {message}
   - Status: 200
   - Invalidate token (optional, for stateful logout)
   - Log logout

5. GET /api/v1/auth/me
   - Header: Authorization (Bearer token)
   - Output: UserResponse
   - Status: 200
   - Error: 401 (not authenticated)
   - Return current user info

REQUIREMENTS:
- Use Depends(get_db) for database access
- Use proper dependency injection for auth
- Validate all inputs with Pydantic
- Return standardized error responses
- Include request IDs in logs
- Proper HTTP status codes
- Docstrings for all endpoints
"""

# ============================================================================
# COPILOT PROMPT 8: Generate scheduler service with Celery
# ============================================================================

"""
Generate the app/services/scheduler.py file with Celery:

Create CeleryScheduler class:

1. Setup Celery:
   - Use Redis as broker
   - Use Redis as result backend
   - Task routing configuration

2. Periodic Tasks:
   @celery.on_after_finalize.connect
   - Register check_all_schemas task (every 60 minutes, configurable)
   - Include time zone handling

3. check_all_schemas() task:
   - Get all active tables
   - Dispatch check_table_schema tasks for each
   - Track total, success, failures
   - Log statistics
   - Alert on critical failures

4. check_table_schema(table_id: UUID) task:
   - Get table and data source
   - Fetch current schema from connector
   - Get last snapshot
   - Compare schemas using SchemaComparator
   - If changes detected:
     - Store new snapshot
     - Create SchemaChange entries
     - Create Alert for user
   - Update table.last_checked_at
   - Handle and log errors
   - Retry on failure (3 attempts, exponential backoff)

5. Retry Configuration:
   - autoretry_for: Exception
   - retry_kwargs: {max_retries: 3}
   - retry_backoff: True
   - retry_backoff_max: 30
   - retry_jitter: True

6. Error Handling:
   - Circuit breaker pattern:
     * Track consecutive failures per data source
     * Disable after 5 failures
     * Auto-enable after 1 hour
   - Create alerts for critical errors
   - Don't retry on auth/permission errors

7. Monitoring:
   - Log task start/completion
   - Track execution time
   - Count changes detected
   - Count errors

Configuration:
- CELERY_BROKER_URL from environment
- CELERY_RESULT_BACKEND from environment
- Task time limit: 300 seconds
- Task soft time limit: 280 seconds

REQUIREMENTS:
- Type hints
- Proper error handling
- Comprehensive logging
- Graceful handling of edge cases
- Circuit breaker implementation
- Database connection cleanup
- Docstrings for all tasks
"""

# ============================================================================
# COPILOT PROMPT 9: Generate all API routes
# ============================================================================

"""
Generate app/routes/ directory with the following files:

1. routes/datasources.py - Data source CRUD endpoints
2. routes/tables.py - Table registration endpoints
3. routes/schema.py - Schema capture and comparison endpoints
4. routes/changes.py - Schema change query endpoints
5. routes/alerts.py - Alert management endpoints

For each file, include:

DATASOURCES.PY:
- POST /api/v1/datasources (create)
- GET /api/v1/datasources (list with pagination)
- GET /api/v1/datasources/{id} (get one)
- PUT /api/v1/datasources/{id} (update)
- DELETE /api/v1/datasources/{id} (delete)
- POST /api/v1/datasources/{id}/test (test connection)

All require authorization, proper validation, error handling, logging

TABLES.PY:
- POST /api/v1/tables (register)
- GET /api/v1/tables (list)
- GET /api/v1/tables/{id} (get one)
- PUT /api/v1/tables/{id} (update)
- DELETE /api/v1/tables/{id} (unregister)

SCHEMA.PY:
- POST /api/v1/schema/capture (capture one table)
- POST /api/v1/schema/capture-bulk (capture all in data source)
- GET /api/v1/schema/{table_id} (get history)
- GET /api/v1/schema/{table_id}/latest (get latest)
- GET /api/v1/schema/{table_id}/compare (compare two snapshots)

CHANGES.PY:
- GET /api/v1/changes (all changes with filters)
- GET /api/v1/changes/table/{table_id} (changes for one table)
- GET /api/v1/changes/table/{table_id}/summary (summary)
- GET /api/v1/changes/recent (recent across all)

ALERTS.PY:
- GET /api/v1/alerts (list user alerts with filters)
- GET /api/v1/alerts/unread-count (unread count)
- PUT /api/v1/alerts/{id} (mark read)
- PUT /api/v1/alerts/mark-all-read (mark all)
- DELETE /api/v1/alerts/{id} (delete)

REQUIREMENTS FOR ALL ROUTES:
- @router decorator with path
- Use Depends(get_db) for database
- Use Depends(get_current_user) for auth
- Use Pydantic schemas for request/response
- Proper HTTP status codes
- Error handling with standardized responses
- Pagination support (limit, offset)
- Filtering support where applicable
- Include request_id in logging
- Docstrings with examples
- Type hints on all parameters
"""

# ============================================================================
# COPILOT PROMPT 10: Generate main.py
# ============================================================================

"""
Generate the app/main.py FastAPI application file:

Create FastAPI app with:

1. Lifespan context manager:
   - Initialize database on startup
   - Start Celery beat scheduler
   - Start background worker monitoring
   - Graceful shutdown with cleanup

2. Middleware stack:
   - CORSMiddleware (allow localhost:3000, production domains)
   - RequestIDMiddleware (generate and track request IDs)
   - LoggingMiddleware (JSON structured logging)
   - ErrorHandlingMiddleware (standardized errors)
   - SecurityHeadersMiddleware (security headers)
   - RateLimitMiddleware (rate limiting)

3. Route registration:
   - Include auth router
   - Include datasources router
   - Include tables router
   - Include schema router
   - Include changes router
   - Include alerts router

4. Exception handlers:
   - Handle SchemaDetectionException
   - Handle ValidationError
   - Handle HTTPException
   - Handle general Exception

5. Health endpoints:
   - GET /health (basic)
   - GET /health/detailed (with component checks)

6. Root endpoint:
   - GET / (API info, links to docs)

7. OpenAPI configuration:
   - Title, description, version
   - OpenAPI URL
   - Docs at /docs
   - ReDoc at /redoc

REQUIREMENTS:
- Proper logging setup
- Environment-based configuration
- Graceful error handling
- Database initialization
- Worker process management
- Metrics exposure at /metrics
- Type hints everywhere
- Docstrings
"""

# ============================================================================
# COPILOT PROMPT 11: Generate Frontend components
# ============================================================================

"""
Generate the frontend directory structure with React components:

LAYOUT COMPONENTS:
1. app/layout.tsx - Root layout with navbar
2. components/Navbar.tsx - Top navigation
3. components/Sidebar.tsx - Dashboard sidebar

AUTH PAGES:
4. app/(auth)/login/page.tsx - Login page
5. app/(auth)/register/page.tsx - Registration page

DASHBOARD PAGES:
6. app/(dashboard)/page.tsx - Dashboard overview
7. app/(dashboard)/datasources/page.tsx - Data sources list
8. app/(dashboard)/tables/page.tsx - Tables list
9. app/(dashboard)/changes/page.tsx - Changes log
10. app/(dashboard)/alerts/page.tsx - Alert center

REUSABLE COMPONENTS:
11. components/AuthForm.tsx - Login/register form
12. components/DataSourceForm.tsx - Add/edit data source
13. components/TableForm.tsx - Register table
14. components/SchemaViewer.tsx - Display schema
15. components/ChangeLog.tsx - Timeline of changes
16. components/Button.tsx - Button component
17. components/Card.tsx - Card wrapper
18. components/Modal.tsx - Modal dialog
19. components/Table.tsx - Data table
20. components/LoadingSpinner.tsx - Loading state
21. components/ErrorBoundary.tsx - Error handling

UTILITIES:
22. lib/api.ts - Axios client
23. lib/auth.ts - Auth utilities
24. lib/store.ts - Zustand stores

REQUIREMENTS FOR EACH:
- Use TypeScript
- Tailwind CSS for styling
- Proper error handling
- Loading states
- Form validation
- Responsive design
- Accessibility (ARIA labels, keyboard navigation)
- Type safety throughout
- Proper component composition
"""

# ============================================================================
# COPILOT PROMPT 12: Generate Docker & Deployment
# ============================================================================

"""
Generate deployment files:

1. Dockerfile:
   - Python 3.11-slim base
   - Multi-stage build (dev & production)
   - Non-root user (appuser)
   - Health check
   - Proper signal handling
   - Resource limits

2. docker-compose.yml:
   - PostgreSQL 15 service
   - Redis 7 service
   - API service (uvicorn)
   - Celery worker service
   - Celery beat service
   - Networking and volumes

3. .github/workflows/ci-cd.yml:
   - Lint (black, flake8, isort)
   - Type check (mypy)
   - Tests (pytest)
   - Build Docker image
   - Push to registry
   - Deploy to staging/production

4. kubernetes/deployment.yaml:
   - 3 replicas
   - Resource requests/limits
   - Liveness probe
   - Readiness probe

5. kubernetes/service.yaml:
   - LoadBalancer or ClusterIP
   - Port configuration

6. kubernetes/configmap.yaml:
   - Non-sensitive configuration

7. kubernetes/secret.yaml:
   - Sensitive data (encrypted)

REQUIREMENTS:
- Production-ready configuration
- Security best practices
- Proper health checks
- Resource limits
- Graceful shutdown
- Log aggregation
- Monitoring integration
"""

# ============================================================================
# EXECUTION INSTRUCTIONS
# ============================================================================

"""
HOW TO USE THIS PROMPT:

1. COPY THIS ENTIRE PROMPT
2. PASTE INTO VSCODE COPILOT CHAT
3. START WITH PROMPT 1 (Generate database.py)
4. FOLLOW THE NUMBERED ORDER
5. CREATE FILES AS COPILOT GENERATES THEM
6. REVIEW AND TEST EACH FILE
7. INTEGRATE INTO YOUR PROJECT

EXPECTED WORKFLOW:
- Prompt 1-3: Database setup (1-2 hours)
- Prompt 4-6: Services (2-3 hours)
- Prompt 7-9: API routes (4-6 hours)
- Prompt 10: Main app (1 hour)
- Prompt 11: Frontend (8-10 hours)
- Prompt 12: Deployment (2-3 hours)

TOTAL: 18-25 hours for complete production system

TESTING:
- Run unit tests: pytest tests/unit/
- Run integration tests: pytest tests/integration/
- Test API: python examples/api_usage_examples.py
- Test frontend: npm run dev

DEPLOYMENT:
1. Local: docker-compose up
2. Staging: kubectl apply -f kubernetes/
3. Production: Follow deployment pipeline
"""
