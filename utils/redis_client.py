import redis

from config import settings

redis_client = redis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True
)

def blacklist_token(token: str, expires_in: int):
    redis_client.set(
        f"blacklist:{token}",
        "true",
        ex=max(1, int(expires_in))
    )

def is_token_blacklisted(token: str) -> bool:
    return redis_client.exists(f"blacklist:{token}") > 0    



def clear_user_loan_cache(user_id: int):
    pattern = f"loans:user:{user_id}:*"

    keys = []

    for key in redis_client.scan_iter(match=pattern, count=100):
        keys.append(key)

        if len(keys) >= 100:
            redis_client.delete(*keys)
            keys.clear()

    if keys:
        redis_client.delete(*keys)



def check_rate_limit(client_ip: str, limit: int = 5, window: int = 60):
    key = f"rate_limit:login:{client_ip}"

    current_count = redis_client.incr(key)

    if current_count == 1:
        redis_client.expire(key, window)

    return current_count <= limit



TOKEN_BUCKET_SCRIPT = """
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local ttl = tonumber(ARGV[3])

local redis_time = redis.call('TIME')
local now = tonumber(redis_time[1]) + tonumber(redis_time[2]) / 1000000

local values = redis.call('HMGET', key, 'tokens', 'last_refill')

local tokens = tonumber(values[1])
local last_refill = tonumber(values[2])

if tokens == nil then
    tokens = capacity
    last_refill = now
end

local elapsed = math.max(0, now - last_refill)

tokens = math.min(
    capacity,
    tokens + (elapsed * refill_rate)
)

local allowed = 0
local retry_after = 0

if tokens >= 1 then
    tokens = tokens - 1
    allowed = 1
else
    retry_after = math.ceil((1 - tokens) / refill_rate)
end

redis.call(
    'HSET',
    key,
    'tokens', tokens,
    'last_refill', now
)

redis.call('EXPIRE', key, ttl)

return {allowed, tokens, retry_after}
"""


def check_token_bucket(
    client_ip: str,
    capacity: int = 5,
    refill_rate: float = 0.1
):
    if capacity < 1 or refill_rate <= 0:
        raise ValueError("Invalid token bucket configuration")

    key = f"rate_limit:token_bucket:login:{client_ip}"

    ttl = max(60, int((capacity / refill_rate) * 2))

    result = redis_client.eval(
        TOKEN_BUCKET_SCRIPT,
        1,
        key,
        capacity,
        refill_rate,
        ttl
    )

    allowed = bool(result[0])
    remaining_tokens = float(result[1])
    retry_after = int(result[2])

    return allowed, remaining_tokens, retry_after
