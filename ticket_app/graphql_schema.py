# ticket_app/graphql_schema.py
# The GraphQL schema, built from Python classes (Strawberry = code-first).
import strawberry
from ticket_app.service import TicketNotFound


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
    @strawberry.field
    def ticket(self,info: strawberry.Info, ticket_id:int) -> TicketType | None:
        service = info.context["service"]
        try:
            ticket_row = service.ticket_id_exists(ticket_id)
        except TicketNotFound:
            return None
        return TicketType(**ticket_row)

schema = strawberry.Schema(query=Query)   # build the schema; Query = the read entry points