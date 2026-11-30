# Module 15 – Performance & Scalability Notes

## 1. Eager Loading

Studied SQLAlchemy eager loading techniques:

- `selectinload()` – Loads related records using separate batch queries.
- `joinedload()` – Loads related records using SQL JOIN.

Observed query counts in the project:

| Approach | SQL Queries |
|---|---:|
| Normal loading | 3 |
| selectinload | 2 |
| joinedload | 1 |

Note: The test database had only 8 loan applications and repeated user relationships, so this was a basic loader comparison, not a conclusive large-scale N+1 benchmark.

## 2. EXPLAIN ANALYZE

- Studied PostgreSQL execution plans.
- Created an index on `loan_applications.user_id`.
- Observed Seq Scan and Index Scan.
- Learned that PostgreSQL may prefer Seq Scan for small tables.

## 3. Indexing

Created index:

`idx_loan_applications_user_id`

Indexes improve read performance but add overhead to INSERT, UPDATE and DELETE operations.

## 4. Connection Pooling

Configured SQLAlchemy:

- pool_size = 10
- max_overflow = 20
- pool_pre_ping = True

Successfully tested 12 simultaneous database connections.

## 5. Load Testing – Locust

Tested FastAPI APIs with 20 simulated users.

| Metric | Result |
|---|---:|
| Total Requests | 204 |
| Failed Requests | 0 |
| Failure Rate | 0% |
| Average Response Time | 16.27 ms |
| 95th Percentile | 19 ms |
| Maximum Response Time | 47 ms |
| RPS | 9.9 |

## 6. Stateless Architecture

Studied how JWT-based authentication allows multiple API instances to handle requests without storing user sessions in server memory.

A load balancer can distribute requests across multiple instances.

## Conclusion

Completed practical exercises covering eager loading, query analysis, indexing, connection pooling, Locust load testing and stateless architecture.