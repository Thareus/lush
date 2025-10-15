import strawberry
from app.resolvers import queries, mutations

# Input Type for creating/updating tasks
@strawberry.input
class TaskInput:
    title: str

# Create schema
schema = strawberry.Schema(query=queries.TaskQueries, mutation=mutations.TaskMutations)
