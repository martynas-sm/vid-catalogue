# use with: uv run python seed.py [--reembed | --if-empty]

import argparse

from auth.security import hash_password
from database import SessionLocal, engine, init_db
from models import Annotation, Catalog, TranscriptChunk, User, Video
from models.base import Base
from services.embeddings import embed_texts, is_embedding_configured


def seed_users(db):
    users_data = [
        {
            "username": "adomas",
            "email": "adomas@example.com",
            "hashed_password": hash_password("Password123!"),
            "role": "admin",
            "is_totp_enabled": False,
        },
        {
            "username": "martynas",
            "email": "martynas@example.com",
            "hashed_password": hash_password("Password123!"),
            "role": "creator",
            "is_totp_enabled": False,
        },
        {
            "username": "viewer_user",
            "email": "viewer@example.com",
            "hashed_password": hash_password("Password123!"),
            "role": "viewer",
            "is_totp_enabled": False,
        },
    ]
    users = [User(**u) for u in users_data]
    db.add_all(users)
    db.flush()
    return users


def seed_catalogs(db, users):
    admin_id = users[0].id
    creator_id = users[1].id

    catalogs_data = [
        {
            "name": "Linear Algebra",
            "description": "Essence of linear algebra, determinants, and transformations.",
            "is_public": True,
            "user_id": admin_id,
        },
        {
            "name": "Web Dev",
            "description": "Web protocols, JavaScript, and backend frameworks.",
            "is_public": True,
            "user_id": creator_id,
        },
        {
            "name": "System Design",
            "description": "Distributed systems and scalable architecture.",
            "is_public": True,
            "user_id": creator_id,
        },
        {
            "name": "DevOps",
            "description": "Docker containers, CI/CD, and deployment.",
            "is_public": True,
            "user_id": admin_id,
        },
        {
            "name": "Mobile Dev",
            "description": "Flutter and cross-platform app development.",
            "is_public": True,
            "user_id": creator_id,
        },
    ]
    catalogs = [Catalog(**c) for c in catalogs_data]
    db.add_all(catalogs)
    db.flush()
    return catalogs


def seed_videos(db, catalogs):
    cat_by_name = {c.name: c.id for c in catalogs}
    videos_data = [
        {
            "catalog_id": cat_by_name["Linear Algebra"],
            "title": "The determinant | Chapter 6, Essence of linear algebra",
            "url": "https://youtu.be/Ip3X9LOh2dk",
            "duration": 620.0,
            "description": "The determinant measures how much areas and volumes scale during a transformation.",
        },
        {
            "catalog_id": cat_by_name["Linear Algebra"],
            "title": "Cross products | Chapter 10, Essence of linear algebra",
            "url": "https://youtu.be/eu6i7WJeinw",
            "duration": 540.0,
            "description": "Geometric intuition behind 2D and 3D cross products and their relation to determinants.",
        },
        {
            "catalog_id": cat_by_name["Linear Algebra"],
            "title": "Eigenvectors and eigenvalues | Chapter 14, Essence of linear algebra",
            "url": "https://youtu.be/PFDu9oVAE-g",
            "duration": 1030.0,
            "description": "Visual understanding of eigenvectors as vectors that remain on their span during linear transformations.",
        },
        {
            "catalog_id": cat_by_name["Web Dev"],
            "title": "Web Development In 2022 - A Practical Guide",
            "url": "https://youtu.be/EqzUcMzfV1w",
            "duration": 5500.0,
            "description": "Comprehensive technology roadmap covering frontend, backend, databases, and APIs.",
        },
        {
            "catalog_id": cat_by_name["Web Dev"],
            "title": "Full HTTP Networking Course – Fetch and REST APIs in JavaScript",
            "url": "https://youtu.be/2JYT5f2isg4",
            "duration": 18500.0,
            "description": "Deep dive into the HTTP protocol, DNS, URLs, headers, and building web crawlers.",
        },
        {
            "catalog_id": cat_by_name["Web Dev"],
            "title": "Spring Boot & Spring Data JPA – Complete Course",
            "url": "https://youtu.be/5rNk7m_zlAg",
            "duration": 27300.0,
            "description": "Complete guide to building RESTful backend APIs with Spring Boot, Dependency Injection, and JPA.",
        },
        {
            "catalog_id": cat_by_name["Web Dev"],
            "title": "Every React Concept Explained in 12 Minutes",
            "url": "https://youtu.be/wIyHSOugGGw",
            "duration": 720.0,
            "description": "Quick breakdown of components, JSX, props, hooks, and state management in React.",
        },
    ]
    videos = [Video(**v) for v in videos_data]
    db.add_all(videos)
    db.flush()
    return videos


def seed_annotations(db, videos, users):
    vid_by_title = {v.title: v.id for v in videos}
    admin_id = users[0].id
    creator_id = users[1].id
    viewer_id = users[2].id

    annotations_data = [
        # Linear algebra annotations owned by admin (adomas)
        {
            "video_id": vid_by_title[
                "The determinant | Chapter 6, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Understanding determinants as scaling factors",
            "from_dur": 0.0,
            "to_dur": 159.0,
        },
        {
            "video_id": vid_by_title[
                "The determinant | Chapter 6, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Interpreting 2D determinants and area scaling",
            "from_dur": 159.0,
            "to_dur": 222.0,
        },
        {
            "video_id": vid_by_title[
                "The determinant | Chapter 6, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Negative determinants and orientation flipping",
            "from_dur": 222.0,
            "to_dur": 333.0,
        },
        {
            "video_id": vid_by_title[
                "The determinant | Chapter 6, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Determinants in 3D: volume scaling",
            "from_dur": 333.0,
            "to_dur": 451.0,
        },
        {
            "video_id": vid_by_title[
                "Cross products | Chapter 10, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "2D cross products & parallelogram area",
            "from_dur": 0.0,
            "to_dur": 140.0,
        },
        {
            "video_id": vid_by_title[
                "Cross products | Chapter 10, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Connecting cross products to determinants",
            "from_dur": 140.0,
            "to_dur": 298.0,
        },
        {
            "video_id": vid_by_title[
                "Cross products | Chapter 10, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "3D cross product geometry & right-hand rule",
            "from_dur": 298.0,
            "to_dur": 405.0,
        },
        {
            "video_id": vid_by_title[
                "Cross products | Chapter 10, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "3D computation trick via matrix determinant",
            "from_dur": 405.0,
            "to_dur": 540.0,
        },
        {
            "video_id": vid_by_title[
                "Eigenvectors and eigenvalues | Chapter 14, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Introduction to eigenvectors and span",
            "from_dur": 0.0,
            "to_dur": 80.0,
        },
        {
            "video_id": vid_by_title[
                "Eigenvectors and eigenvalues | Chapter 14, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Geometric interpretation of vectors staying on their span",
            "from_dur": 80.0,
            "to_dur": 179.0,
        },
        {
            "video_id": vid_by_title[
                "Eigenvectors and eigenvalues | Chapter 14, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Eigenvalues defined as scaling factors",
            "from_dur": 179.0,
            "to_dur": 315.0,
        },
        {
            "video_id": vid_by_title[
                "Eigenvectors and eigenvalues | Chapter 14, Essence of linear algebra"
            ],
            "user_id": admin_id,
            "text": "Computing eigenvectors and characteristic polynomial",
            "from_dur": 315.0,
            "to_dur": 456.0,
        },
        # Web Dev annotations owned by creator (martynas)
        {
            "video_id": vid_by_title["Web Development In 2022 - A Practical Guide"],
            "user_id": creator_id,
            "text": "Web developer career paths and core HTML/CSS tools",
            "from_dur": 234.0,
            "to_dur": 1103.0,
        },
        {
            "video_id": vid_by_title["Web Development In 2022 - A Practical Guide"],
            "user_id": creator_id,
            "text": "JavaScript fundamentals and language features",
            "from_dur": 1103.0,
            "to_dur": 1885.0,
        },
        {
            "video_id": vid_by_title["Web Development In 2022 - A Practical Guide"],
            "user_id": creator_id,
            "text": "Frontend frameworks overview (React, Vue, Angular)",
            "from_dur": 1885.0,
            "to_dur": 3111.0,
        },
        {
            "video_id": vid_by_title["Web Development In 2022 - A Practical Guide"],
            "user_id": creator_id,
            "text": "Backend web frameworks, databases, and REST APIs",
            "from_dur": 3400.0,
            "to_dur": 4230.0,
        },
        {
            "video_id": vid_by_title[
                "Full HTTP Networking Course – Fetch and REST APIs in JavaScript"
            ],
            "user_id": creator_id,
            "text": "Ch 1 - Why HTTP and protocol fundamentals",
            "from_dur": 212.0,
            "to_dur": 1651.0,
        },
        {
            "video_id": vid_by_title[
                "Full HTTP Networking Course – Fetch and REST APIs in JavaScript"
            ],
            "user_id": creator_id,
            "text": "Ch 2 - DNS lookup and domain resolution",
            "from_dur": 1651.0,
            "to_dur": 2891.0,
        },
        {
            "video_id": vid_by_title[
                "Full HTTP Networking Course – Fetch and REST APIs in JavaScript"
            ],
            "user_id": creator_id,
            "text": "Ch 3 - URIs, URLs, and path anatomy",
            "from_dur": 2891.0,
            "to_dur": 4581.0,
        },
        {
            "video_id": vid_by_title[
                "Full HTTP Networking Course – Fetch and REST APIs in JavaScript"
            ],
            "user_id": creator_id,
            "text": "Ch 8 - HTTP Methods and REST conventions",
            "from_dur": 9669.0,
            "to_dur": 11800.0,
        },
        {
            "video_id": vid_by_title["Spring Boot & Spring Data JPA – Complete Course"],
            "user_id": creator_id,
            "text": "Spring Boot fundamentals and bean management",
            "from_dur": 64.0,
            "to_dur": 4273.0,
        },
        {
            "video_id": vid_by_title["Spring Boot & Spring Data JPA – Complete Course"],
            "user_id": creator_id,
            "text": "Dependency Injection (DI) and inversion of control",
            "from_dur": 4273.0,
            "to_dur": 7031.0,
        },
        {
            "video_id": vid_by_title["Spring Boot & Spring Data JPA – Complete Course"],
            "user_id": creator_id,
            "text": "Spring REST controllers and endpoint mapping",
            "from_dur": 7031.0,
            "to_dur": 12008.0,
        },
        {
            "video_id": vid_by_title["Spring Boot & Spring Data JPA – Complete Course"],
            "user_id": creator_id,
            "text": "Spring Data JPA repositories and entity relations",
            "from_dur": 12008.0,
            "to_dur": 17298.0,
        },
        # React annotations: multi-ownership (creator, viewer, unowned)
        {
            "video_id": vid_by_title["Every React Concept Explained in 12 Minutes"],
            "user_id": creator_id,
            "text": "Components and JSX syntax basics",
            "from_dur": 11.0,
            "to_dur": 109.0,
        },
        {
            "video_id": vid_by_title["Every React Concept Explained in 12 Minutes"],
            "user_id": creator_id,
            "text": "Props, Children, and component composition",
            "from_dur": 109.0,
            "to_dur": 305.0,
        },
        {
            "video_id": vid_by_title["Every React Concept Explained in 12 Minutes"],
            "user_id": viewer_id,
            "text": "State management and re-rendering flow",
            "from_dur": 305.0,
            "to_dur": 391.0,
        },
        {
            "video_id": vid_by_title["Every React Concept Explained in 12 Minutes"],
            "user_id": None,
            "text": "Hooks and useEffect lifecycle handling",
            "from_dur": 391.0,
            "to_dur": 502.0,
        },
    ]
    annotations = [Annotation(**a) for a in annotations_data]
    db.add_all(annotations)
    db.flush()
    return annotations


def seed_transcripts(db, videos):
    vid_by_title = {v.title: v.id for v in videos}

    transcript_map: dict[str, list[tuple[float, float, str]]] = {
        "The determinant | Chapter 6, Essence of linear algebra": [
            (
                0.0,
                159.0,
                "Linear transformations stretch or squish space. Watching how a unit square changes gives us a single number called the determinant that captures the factor by which areas scale.",
            ),
            (
                159.0,
                222.0,
                "If a 2x2 matrix transforms the unit square into a parallelogram of area six, the determinant of that matrix is six. When space collapses onto a line or single point, the determinant equals zero.",
            ),
            (
                222.0,
                333.0,
                "Determinants can also be negative when a linear transformation flips the orientation of space, inverting the relative order of the i-hat and j-hat basis vectors.",
            ),
            (
                333.0,
                451.0,
                "In three dimensions, the determinant measures how much the volume of the unit cube scales, and a negative value indicates a flip according to the right-hand rule.",
            ),
        ],
        "Cross products | Chapter 10, Essence of linear algebra": [
            (
                0.0,
                140.0,
                "In two dimensions, the cross product of two vectors v and w equals the signed area of the parallelogram they span, positive when v is to the right of w.",
            ),
            (
                140.0,
                298.0,
                "Computing that parallelogram area is identical to taking the determinant of the 2x2 matrix whose columns are the coordinates of v and w.",
            ),
            (
                298.0,
                405.0,
                "The true 3D cross product takes two vectors and produces a new vector perpendicular to both, whose length equals the parallelogram area and whose direction follows the right-hand rule.",
            ),
            (
                405.0,
                540.0,
                "Using duality and a 3x3 determinant with basis vectors i, j, and k in the first column provides a clean algebraic formula for computing any 3D cross product.",
            ),
        ],
        "Eigenvectors and eigenvalues | Chapter 14, Essence of linear algebra": [
            (
                0.0,
                80.0,
                "Most vectors are knocked off their own span when a linear transformation is applied, rotating away from the line passing through the origin and their tip.",
            ),
            (
                80.0,
                179.0,
                "Special vectors that stay on their original span—only getting stretched or squished by the matrix—are called eigenvectors of that transformation.",
            ),
            (
                179.0,
                315.0,
                "The factor by which an eigenvector is scaled during the transformation is its corresponding eigenvalue, which can stretch, shrink, or reverse the vector's direction.",
            ),
            (
                315.0,
                456.0,
                "To find eigenvalues and eigenvectors algebraically, we solve det(A - lambda*I) = 0 using the characteristic polynomial so the matrix squishes space onto a lower dimension.",
            ),
        ],
        "Web Development In 2022 - A Practical Guide": [
            (
                234.0,
                1103.0,
                "Modern web development starts with semantic HTML, responsive CSS layout techniques like Flexbox and Grid, and developer tooling in the browser.",
            ),
            (
                1103.0,
                1885.0,
                "JavaScript powers interactive client-side applications with asynchronous promises, fetch requests, modules, and TypeScript static type checking.",
            ),
            (
                1885.0,
                3111.0,
                "Component-based frontend frameworks such as React, Vue, and Angular manage reactive state, routing, and modular UI rendering in single-page applications.",
            ),
            (
                3400.0,
                4230.0,
                "On the server side, backend frameworks expose REST APIs backed by relational databases like PostgreSQL, handling authentication, validation, and cloud deployment.",
            ),
        ],
        "Full HTTP Networking Course – Fetch and REST APIs in JavaScript": [
            (
                212.0,
                1651.0,
                "HTTP is the request-response application protocol of the web, allowing clients and servers to exchange structured headers, status codes, and JSON payloads.",
            ),
            (
                1651.0,
                2891.0,
                "Before sending an HTTP request, DNS translates human-readable domain names into IP addresses so packets can reach the target web server.",
            ),
            (
                2891.0,
                4581.0,
                "Every URL encodes the scheme, host, port, path, and query parameters that tell the backend router which resource or search filter is being requested.",
            ),
            (
                9669.0,
                11800.0,
                "RESTful APIs map standard HTTP methods—GET, POST, PUT, and DELETE—to resource operations while returning appropriate status codes like 200, 201, 204, 401, 403, and 404.",
            ),
        ],
        "Spring Boot & Spring Data JPA – Complete Course": [
            (
                64.0,
                4273.0,
                "Spring Boot streamlines Java backend development with auto-configuration, embedded servlet containers, and application context bean management.",
            ),
            (
                4273.0,
                7031.0,
                "Dependency Injection and Inversion of Control decouple service components from concrete implementations, making applications modular and easier to test.",
            ),
            (
                7031.0,
                12008.0,
                "REST controllers bind HTTP routes, path variables, query parameters, and JSON request bodies to service layer methods with validation.",
            ),
            (
                12008.0,
                17298.0,
                "Spring Data JPA maps entity classes and foreign-key relationships to SQL tables and generates repository queries automatically.",
            ),
        ],
        "Every React Concept Explained in 12 Minutes": [
            (
                11.0,
                109.0,
                "React applications are composed of reusable function components that return declarative JSX markup describing what the user interface should look like.",
            ),
            (
                109.0,
                305.0,
                "Data flows downward from parent to child components through immutable props and nested children elements.",
            ),
            (
                305.0,
                391.0,
                "Component state created with useState triggers reactive re-rendering whenever user interactions update application data.",
            ),
            (
                391.0,
                502.0,
                "Hooks like useEffect synchronize components with external systems such as REST API fetches, timers, and browser event listeners.",
            ),
        ],
    }

    chunks: list[TranscriptChunk] = []
    for title, entries in transcript_map.items():
        video_id = vid_by_title[title]
        for idx, (start_time, end_time, text) in enumerate(entries):
            chunks.append(
                TranscriptChunk(
                    video_id=video_id,
                    chunk_index=idx,
                    start_time=start_time,
                    end_time=end_time,
                    text=text,
                )
            )
    db.add_all(chunks)
    db.flush()
    return chunks


def _embed_all_records(db) -> tuple[int, int]:
    if not is_embedding_configured():
        return 0, 0

    chunks = db.query(TranscriptChunk).order_by(TranscriptChunk.id.asc()).all()
    if chunks:
        chunk_vectors = embed_texts(
            [c.text for c in chunks], task_type="RETRIEVAL_DOCUMENT"
        )
        for chunk, vec in zip(chunks, chunk_vectors):
            if vec is not None:
                chunk.embedding = vec

    annotations = db.query(Annotation).order_by(Annotation.id.asc()).all()
    if annotations:
        ann_vectors = embed_texts(
            [a.text for a in annotations], task_type="RETRIEVAL_DOCUMENT"
        )
        for ann, vec in zip(annotations, ann_vectors):
            if vec is not None:
                ann.embedding = vec

    db.commit()
    embedded_chunks = sum(1 for c in chunks if c.embedding is not None)
    embedded_anns = sum(1 for a in annotations if a.embedding is not None)
    return embedded_chunks, embedded_anns


def seed_all(if_empty: bool = False) -> None:
    if not if_empty:
        Base.metadata.drop_all(bind=engine)
    init_db()

    with SessionLocal() as db:
        if if_empty and db.query(User).first() is not None:
            print("Database already populated; skipping seed (--if-empty).")
            return

        users = seed_users(db)
        catalogs = seed_catalogs(db, users)
        videos = seed_videos(db, catalogs)
        annotations = seed_annotations(db, videos, users)
        chunks = seed_transcripts(db, videos)
        db.commit()

        emb_chunks, emb_anns = _embed_all_records(db)
        print(
            f"Seeded {len(users)} users, {len(catalogs)} catalogs, "
            f"{len(videos)} videos, {len(annotations)} annotations ({emb_anns} embedded), "
            f"{len(chunks)} transcript chunks ({emb_chunks} embedded)."
        )


def reembed_existing() -> None:
    init_db()
    with SessionLocal() as db:
        if not is_embedding_configured():
            print(
                "Embedding provider is not configured "
                "(set VERTEX_PROJECT_ID or GEMINI_API_KEY); skipping re-embed."
            )
            return
        emb_chunks, emb_anns = _embed_all_records(db)
        print(
            f"Re-embedded {emb_chunks} transcript chunks and {emb_anns} annotations."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed ClipNote database.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--reembed",
        action="store_true",
        help="Recompute embeddings for existing transcript chunks and annotations without resetting data.",
    )
    group.add_argument(
        "--if-empty",
        action="store_true",
        help="Seed initial data only if the users table is empty.",
    )
    args = parser.parse_args()

    if args.reembed:
        reembed_existing()
    else:
        seed_all(if_empty=args.if_empty)


if __name__ == "__main__":
    main()
