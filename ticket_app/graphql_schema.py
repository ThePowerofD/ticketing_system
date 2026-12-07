# ticket_app/graphql_schema.py
# The GraphQL schema, built from Python classes (Strawberry = code-first).
import strawberry


@strawberry.type
class TicketType:
    id: int
    title: str
    priority: str
    owner_id: int


@strawberry.type                 # turns this class into a GraphQL type
class Query:                     # special type: its fields are the entry points (the "menu")
    @strawberry.field
    def tickets(self, info: strawberry.Info) -> list[TicketType]:
        service = info.context["service"]
        ticket_rows = service.list_all()
        return [TicketType(**t) for t in ticket_rows]

schema = strawberry.Schema(query=Query)   # build the schema; Query = the read entry points