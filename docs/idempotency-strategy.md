# Idempotency Strategy – Bank Loan Application

## Problem

If a user submits the same loan application multiple times
because of a network issue or accidental retry, duplicate
loan applications may be created.

## Solution

We will use an Idempotency-Key header for loan creation API.

Example:

Idempotency-Key: loan-user3-abc123

## How It Works

1. Client generates a unique Idempotency-Key for every new loan request.
2. Client sends this key in the request header.
3. Backend checks whether this key already exists.
4. If the key is new, backend creates the loan application
   and stores the key with the response.
5. If the same key is received again, backend returns the
   previously stored response instead of creating another loan.
6. If the same key is used with a different request body,
   backend returns 409 Conflict.

## Storage

A persistent database table with a unique constraint on
user_id and idempotency_key can store the key and request result.

## Concurrency

The key reservation and loan creation must be handled
atomically to prevent duplicate records during simultaneous requests.

## Conclusion

Idempotency helps prevent duplicate loan applications
when clients retry requests due to network failures.
