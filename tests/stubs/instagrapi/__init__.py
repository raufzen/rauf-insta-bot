"""Minimal instagrapi stub so bot.py imports offline in tests."""


class Client:
    def __init__(self, *args, **kwargs):
        self.uuid = "stub-uuid"
        self.user_id = "999"
        self.username = "stub"

    def login_by_sessionid(self, sid):
        return True

    def login(self, u, p):
        return True

    def direct_threads(self, amount=20, thread_message_limit=10):
        return []

    def direct_send(self, text, thread_ids=None, **kw):
        return True

    def private_request(self, *a, **k):
        return {"status": "ok"}

    def user_id_from_username(self, name):
        return "555"

    def get_timeline_feed(self):
        return {}
