# Lush Task API

This project implements a task management API with FastAPI and GraphQL/Strawberry, supported by an SQLite database.

## Technologies
- FastAPI for the ASGI application.
- Strawberry GraphQL for schema definition and routing.
- SQLAlchemy ORM backed by SQLite
  - file-based in production, in-memory for tests
- Pytest with FastAPI's TestClient for integration-style test coverage.

## Project Layout
- `test_app.py` - Pytest test suite
- `lush.db`
- `requirements.txt`
- `README.md`
- `app/` - Main application package
  - `main.py` - FastAPI application setup with CORS and GraphQL router
  - `database.py` - Database configuration and session management
  - `schema.py` - GraphQL schema definition using Strawberry
  - `models/`
    - `task.py` - Task model definition
  - `resolvers/`
    - `mutations.py` - GraphQL mutation resolvers
    - `queries.py` - GraphQL query resolvers
  - `types/`
    - `task.py` - Strawberry Task type definitions

## Getting Started
1. **Create a virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   source .venv/bin/activate  # macOS/Linux
   ```
2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
3. **Initialise the database (first run only)**  
   The SQLite database (`lush.db`) is created automatically on first access; no manual migrations are required.
4. **Run the app**
from the project root directory run:
   ```bash
   uvicorn app.main:app --reload
   ```

After these steps, the API is now available at `http://127.0.0.1:8000` and the graphql explorer is available at `http://127.0.0.1:8000/graphql`.

## GraphQL Reference

There is a health check endpoint available at `GET /health` → `{"status": "healthy"}`

### GraphQL Endpoint
Endpoint: `POST /graphql`

### Schema
```graphql
  Task {
    id: Int
    title: String
    completed: Boolean
    created_at: DateTime
    updated_at: DateTime
  }
```
### Queries
- `task(id: Int!): Task` – fetch a single task by identifier.
- `tasks(search: String): [Task!]!` – return tasks ordered by newest first; supply a `search` prefix to filter by title.

### Mutations
- `addTask(title: String!): Task!` – create a new task (defaults to `completed = false`).
- `toggleTask(id: Int!): Task` – flip the completion flag; returns `null` if the task is missing.
- `deleteTask(id: Int!): Task` – remove a task and return its last known data; returns `null` if missing.

### Sample Operations
```graphql
# Create a task
mutation {
  addTask(title: "Lush Interview") {
    id
    title
    completed
  }
}

# List active tasks containing "Lush"
query {
  tasks(search: "Lush") {
    id
    title
    completed
  }
}
```

## Running Tests
Execute the automated suite from the project root:

```bash
pytest
```

Tests spin up a SQLite database in-memory, and exercise the GraphQL layer through FastAPI's test client, covering creation, retrieval, search, toggling, and deletion flows.

## Bonus points

### How would you handle more complex error scenarios?
GraphQL has a convention for structuring error responses, including the fields 'message', 'locations', and 'path', and sometimes these are combined with the 'extensions' field at top-level, which can be defined to provide contextual information. This has not been implemented, which would be the first step towards having useful error messages. Then, to manage the complexity of these error messages as different scenarios accrue, domain-specific error types can be defined within Strawberry, and unionised with the success payloads. These unionised types form the return types for each endpoint. Error types can be reused, contributing to a more readable, maintainable and scalable codebase, and clients are able to retrieve more specific information about the error using __typename, which may help with error handling.

### Additional Queries and Mutations
- Add a rename task mutation endpoint.
- Add an endpoint to retrieve a list of only uncompleted tasks, showing the name and date_created.