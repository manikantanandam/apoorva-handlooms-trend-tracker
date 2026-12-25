from dataclasses import dataclass, field, asdict

FIELDS = [
    "platform", "post_id", "url", "title", "caption", "author", "posted_at",
    "thumbnail", "views", "likes", "comments", "shares", "top_comments", "query",
]


@dataclass
class Post:
    platform: str
    post_id: str
    url: str = ""
    title: str = ""
    caption: str = ""
    author: str = ""
    posted_at: str = ""  # ISO 8601 UTC
    thumbnail: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0  # only Facebook exposes this; 0 elsewhere means "not available"
    top_comments: str = ""  # " || "-joined comment texts, where the API allows reading them
    query: str = ""

    def row(self) -> dict:
        return asdict(self)

    @property
    def text(self) -> str:
        return " ".join([self.title, self.caption, self.top_comments, self.query]).lower()
