
from database import engine

connections = []

try:
    print("Initial Pool Status:")
    print(engine.pool.status())

    # Checkout 12 database connections
    for i in range(12):
        connection = engine.connect()
        connections.append(connection)
        print(f"Connection {i + 1} acquired")

    print("\nPool Status After Acquiring Connections:")
    print(engine.pool.status())

finally:
    # Release all connections
    for connection in connections:
        connection.close()

    print("\nPool Status After Releasing Connections:")
    print(engine.pool.status())
