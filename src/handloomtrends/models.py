from dataclasses import dataclass, field, asdict

CAPTION_CHARS = 2000  # sellers often list colour, border and pallu at the end of a long caption

FIELDS = [
    "platform", "post_id", "url", "title", "caption", "author", "posted_at",
    "thumbnail", "views", "likes", "comments", "shares", "top_comments", "query", "photo_colour", "format",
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
    photo_colour: str = ""  # main colour of the thumbnail (photo.py), "" when unread
    format: str = ""  # YouTube: Video, Short or Live; Instagram: Photo, Carousel or Reel; "" before it was recorded

    def row(self) -> dict:
        return asdict(self)

    @property
    def text(self) -> str:
        return " ".join([self.title, self.caption, self.top_comments, self.query]).lower()
