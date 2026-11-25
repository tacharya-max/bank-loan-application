from fastapi import Header, HTTPException


class VerifyAPIKey:

    def __init__(self, expected_key):
        self.expected_key = expected_key

    def __call__(self, x_api_key: str = Header()):
        if x_api_key != self.expected_key:
            raise HTTPException(
                status_code=401,
                detail="Invalid API Key"
            )

        return True