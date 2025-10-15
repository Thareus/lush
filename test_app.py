import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from app.database import Base
from app.schema import schema
from strawberry.fastapi import BaseContext, GraphQLRouter

# Test database setup - use in-memory SQLite
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@contextmanager
def get_test_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create test database and tables
@pytest.fixture(scope="function")
def test_db():
    # Drop all tables from test engine first, to ensure a clean state
    Base.metadata.drop_all(bind=test_engine)
    
    # Recreate all tables
    Base.metadata.create_all(bind=test_engine)
    
    # Get a test DB session
    db = TestingSessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
        # Clean up tables
        Base.metadata.drop_all(bind=test_engine)

# Create a test FastAPI app with our test database
@pytest.fixture
def test_app(test_db):
    # Create a fresh FastAPI app for testing
    test_app = FastAPI()
    
    # Add CORS middleware to match the main app
    test_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Create a context class that uses our test database session
    class TestContext(BaseContext):
        def __init__(self):
            self.db = test_db
        
        def __del__(self):
            # Don't close the session here as the fixture handles it
            pass
    
    # Create and include GraphQL router with test context
    graphql_router = GraphQLRouter(
        schema,
        context_getter=TestContext
    )
    test_app.include_router(graphql_router, prefix="/graphql")
    
    # Add health check endpoint
    @test_app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    return test_app

# Test client that uses our test app
@pytest.fixture
def client(test_app):
    with TestClient(test_app) as test_client:
        yield test_client

# Test data
TEST_TASK = {
    "title": "Test Task 1",
    "completed": False
}

# Helper function to create a task
def create_test_task(client, title="Test Task"):
    query = """
    mutation AddTask($title: String!) {
        addTask(title: $title) {
            id
            title
            completed
        }
    }
    """
    response = client.post(
        "/graphql",
        json={"query": query, "variables": {"title": title}}
    )
    return response

# Tests
class TestTaskAPI:
    def test_health_check(self, client):
        """Test the health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
    
    def test_add_task(self, client):
        """Test adding a new task"""
        response = create_test_task(client, "New Test Task")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "addTask" in data["data"]
        assert data["data"]["addTask"]["title"] == "New Test Task"
        assert data["data"]["addTask"]["completed"] is False
    
    def test_get_task(self, client):
        """Test retrieving a single task"""
        # First, create a task
        create_response = create_test_task(client, "Task to Retrieve")
        task_id = create_response.json()["data"]["addTask"]["id"]
        
        # Now try to retrieve it
        query = """
        query GetTask($id: Int!) {
            task(id: $id) {
                id
                title
                completed
            }
        }
        """
        response = client.post(
            "/graphql",
            json={"query": query, "variables": {"id": int(task_id)}}
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["task"]["id"] == int(task_id)
        assert data["data"]["task"]["title"] == "Task to Retrieve"
    
    def test_get_nonexistent_task(self, client):
        """Test retrieving a task that doesn't exist"""
        query = """
        query GetTask($id: Int!) {
            task(id: $id) {
                id
            }
        }
        """
        response = client.post(
            "/graphql",
            json={"query": query, "variables": {"id": 99999}}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["task"] is None
    
    def test_get_all_tasks(self, client):
        """Test retrieving all tasks"""
        # Create some test tasks
        create_test_task(client, "Task 1")
        create_test_task(client, "Task 2")
        
        query = """
        query {
            tasks {
                id
                title
                completed
            }
        }
        """
        response = client.post("/graphql", json={"query": query})
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert len(data["data"]["tasks"]) >= 2
    
    def test_search_tasks(self, client):
        """Test searching tasks by title"""
        # Create test tasks
        create_test_task(client, "Find Me")
        create_test_task(client, "Don't Find Me")
        create_test_task(client, "Find Me Too")
        
        query = """
        query SearchTasks($search: String) {
            tasks(search: $search) {
                title
            }
        }
        """
        # Search for tasks containing "Find Me" (exact match)
        response = client.post(
            "/graphql",
            json={"query": query, "variables": {"search": "Find Me"}}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["tasks"]) == 2
        titles = [task["title"] for task in data["data"]["tasks"]]
        assert "Find Me" in titles
        assert "Find Me Too" in titles
        assert "Don't Find Me" not in titles
    
    def test_toggle_task(self, client):
        """Test toggling a task's completed status"""
        # Create a task
        create_response = create_test_task(client, "Task to Toggle")
        task_id = create_test_task(client, "Task to Toggle").json()["data"]["addTask"]["id"]
        
        # Toggle the task
        toggle_query = """
        mutation ToggleTask($id: Int!) {
            toggleTask(id: $id) {
                id
                completed
            }
        }
        """
        toggle_response = client.post(
            "/graphql",
            json={"query": toggle_query, "variables": {"id": int(task_id)}}
        )
        assert toggle_response.status_code == 200
        toggle_data = toggle_response.json()
        assert toggle_data["data"]["toggleTask"]["completed"] is True
        
        # Toggle it back
        toggle_response = client.post(
            "/graphql",
            json={"query": toggle_query, "variables": {"id": int(task_id)}}
        )
        assert toggle_response.status_code == 200
        toggle_data = toggle_response.json()
        assert toggle_data["data"]["toggleTask"]["completed"] is False
    
    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist"""
        toggle_query = """
        mutation ToggleTask($id: Int!) {
            toggleTask(id: $id) {
                id
            }
        }
        """
        response = client.post(
            "/graphql",
            json={"query": toggle_query, "variables": {"id": 99999}}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["toggleTask"] is None
    
    def test_delete_task(self, client):
        """Test deleting a task"""
        # Create a task to delete
        create_response = create_test_task(client, "Task to Delete")
        task_id = create_response.json()["data"]["addTask"]["id"]
        
        # Delete the task
        delete_query = """
        mutation DeleteTask($id: Int!) {
            deleteTask(id: $id) {
                id
                title
            }
        }
        """
        delete_response = client.post(
            "/graphql",
            json={"query": delete_query, "variables": {"id": int(task_id)}}
        )
        assert delete_response.status_code == 200
        delete_data = delete_response.json()
        assert delete_data["data"]["deleteTask"]["id"] == int(task_id)
        
        # Verify the task is deleted
        get_query = """
        query GetTask($id: Int!) {
            task(id: $id) {
                id
            }
        }
        """
        get_response = client.post(
            "/graphql",
            json={"query": get_query, "variables": {"id": int(task_id)}}
        )
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["data"]["task"] is None
    
    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist"""
        delete_query = """
        mutation DeleteTask($id: Int!) {
            deleteTask(id: $id) {
                id
            }
        }
        """
        response = client.post(
            "/graphql",
            json={"query": delete_query, "variables": {"id": 99999}}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["deleteTask"] is None
