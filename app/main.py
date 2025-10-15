from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import BaseContext, GraphQLRouter

# Import database and models
from app.database import Base, engine, SessionLocal
from app.schema import schema

# Create database tables
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title="Lush Task API",
    description="A GraphQL API for managing tasks",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RequestContext(BaseContext):
    def __init__(self):
        # Add db to context for easier access in resolvers
        self.db = SessionLocal()

    def __del__(self):
        # Close db session
        self.db.close()


# Create GraphQL router
graphql_router = GraphQLRouter(schema, context_getter=RequestContext)

# Mount GraphQL endpoint
app.include_router(graphql_router, prefix="/graphql")

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
