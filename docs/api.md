# Video Catalogs API — OpenAPI specifikacija

Versija: `1.0.0` · OpenAPI `3.1.0` · Pilnas JSON šaltinis: [`backend/openapi.json`](../backend/openapi.json)

## Prieigos taškų santrauka

| Metodas | Kelias | Aprašymas | Galimi atsako kodai |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Register a new user account | `201`, `400`, `422` |
| `GET` | `/auth/me` | Get authenticated user's profile | `200`, `401` |
| `POST` | `/auth/token` | OAuth2 password flow token endpoint for Swagger UI authorization | `200`, `401`, `422` |
| `POST` | `/auth/login` | Authenticate user and issue access and refresh tokens (JSON) | `200`, `401`, `422` |
| `POST` | `/auth/refresh` | Refresh access token using active refresh token | `200`, `401`, `422` |
| `POST` | `/auth/logout` | Revoke refresh token session (logout) | `200`, `422` |
| `POST` | `/auth/2fa/setup` | Initialize TOTP 2FA setup for authenticated user | `200`, `401` |
| `POST` | `/auth/2fa/verify` | Verify TOTP code and enable 2FA for authenticated user | `200`, `400`, `401`, `422` |
| `GET` | `/catalogs` | List catalogs with pagination, visibility, and filtering | `200`, `422` |
| `POST` | `/catalogs` | Create a new catalog | `201`, `403`, `422` |
| `GET` | `/catalogs/{catalog_id}` | Get a catalog by ID | `200`, `401`, `403`, `404`, `422` |
| `PUT` | `/catalogs/{catalog_id}` | Replace a catalog by ID | `200`, `403`, `404`, `422` |
| `DELETE` | `/catalogs/{catalog_id}` | Delete a catalog by ID | `204`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/dashboard` | Get composite catalog dashboard | `200`, `401`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/videos` | List videos in a catalog with pagination and filtering | `200`, `401`, `403`, `404`, `422` |
| `POST` | `/catalogs/{catalog_id}/videos` | Create a new video in a catalog | `201`, `401`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/videos/{video_id}` | Get a video by ID within a catalog | `200`, `401`, `403`, `404`, `422` |
| `PUT` | `/catalogs/{catalog_id}/videos/{video_id}` | Replace a video by ID within a catalog | `200`, `401`, `403`, `404`, `422` |
| `DELETE` | `/catalogs/{catalog_id}/videos/{video_id}` | Delete a video by ID within a catalog | `204`, `401`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/videos/{video_id}/annotations` | List annotations for a video with pagination and filtering | `200`, `401`, `403`, `404`, `422` |
| `POST` | `/catalogs/{catalog_id}/videos/{video_id}/annotations` | Create a new annotation for a video | `201`, `401`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}` | Get an annotation by ID | `200`, `401`, `403`, `404`, `422` |
| `PUT` | `/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}` | Replace an annotation by ID | `200`, `403`, `404`, `422` |
| `DELETE` | `/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}` | Delete an annotation by ID | `204`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/videos/{video_id}/transcript` | Get transcript chunks for a video | `200`, `401`, `403`, `404`, `422` |
| `PUT` | `/catalogs/{catalog_id}/videos/{video_id}/transcript` | Replace transcript chunks for a video from raw text or explicit chunks | `200`, `401`, `403`, `404`, `422` |
| `DELETE` | `/catalogs/{catalog_id}/videos/{video_id}/transcript` | Delete all transcript chunks for a video | `204`, `401`, `403`, `404`, `422` |
| `POST` | `/catalogs/{catalog_id}/videos/{video_id}/transcript/fetch` | Auto-fetch YouTube transcript captions for a video | `200`, `401`, `403`, `404`, `422` |
| `GET` | `/catalogs/{catalog_id}/search` | Semantic and keyword fallback search across transcripts and annotations in a catalog | `200`, `401`, `403`, `404`, `422` |
| `GET` | `/users` | List users with pagination and filtering | `200`, `422` |
| `GET` | `/users/{user_id}` | Get a user by ID | `200`, `404`, `422` |
| `PUT` | `/users/{user_id}` | Replace a user by ID | `200`, `404`, `409`, `422` |
| `DELETE` | `/users/{user_id}` | Delete a user by ID | `204`, `404`, `422` |
| `GET` | `/admin/videos` | Admin list of all videos across catalogs without N+1 queries | `200`, `422` |
| `GET` | `/admin/annotations` | Admin list of all annotations across catalogs without N+1 queries | `200`, `422` |
| `GET` | `/health` | Health check probe | `200` |

## Authentication

### `POST /auth/register`
Register a new user account

**Užklausos pavyzdys (`application/json`):**
```json
{
  "username": "adomas",
  "email": "adomas@example.com",
  "password": "secretpassword123"
}
```

**Galimi rezultatai:**
- `201` — Successful Response
```json
{
  "username": "adomas",
  "email": "adomas@example.com",
  "role": "admin",
  "id": 1,
  "is_totp_enabled": false,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "self": "/users/1"
  }
}
```
- `400` — Username or email already registered
- `422` — Validation Error

### `GET /auth/me`
Get authenticated user's profile

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "username": "adomas",
  "email": "adomas@example.com",
  "role": "admin",
  "id": 1,
  "is_totp_enabled": false,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "self": "/users/1"
  }
}
```
- `401` — Could not validate credentials

### `POST /auth/token`
OAuth2 password flow token endpoint for Swagger UI authorization

**Užklausos tipas:** `application/x-www-form-urlencoded` (`username`, `password`)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "a1b2c3d4e5f6g7h8...",
  "token_type": "bearer"
}
```
- `401` — Invalid credentials or missing/invalid 2FA code
- `422` — Validation Error

### `POST /auth/login`
Authenticate user and issue access and refresh tokens (JSON)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "username": "adomas",
  "password": "secretpassword123",
  "totp_code": "123456"
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "a1b2c3d4e5f6g7h8...",
  "token_type": "bearer"
}
```
- `401` — Invalid credentials or missing/invalid 2FA code
- `422` — Validation Error

### `POST /auth/refresh`
Refresh access token using active refresh token

**Užklausos pavyzdys (`application/json`):**
```json
{
  "refresh_token": "a1b2c3d4e5f6g7h8..."
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```
- `401` — Invalid or expired refresh token
- `422` — Validation Error

### `POST /auth/logout`
Revoke refresh token session (logout)

**Parametrai:**
- `authorization` (`header`, pasirinktinis)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "refresh_token": "a1b2c3d4e5f6g7h8..."
}
```

**Galimi rezultatai:**
- `200` — Successful Response
- `422` — Validation Error

### `POST /auth/2fa/setup`
Initialize TOTP 2FA setup for authenticated user

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "secret": "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP",
  "otpauth_uri": "otpauth://totp/VideoCatalogue:adomas?secret=JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP&issuer=VideoCatalogue"
}
```
- `401` — Could not validate credentials

### `POST /auth/2fa/verify`
Verify TOTP code and enable 2FA for authenticated user

**Užklausos pavyzdys (`application/json`):**
```json
{
  "code": "123456"
}
```

**Galimi rezultatai:**
- `200` — Successful Response
- `400` — Invalid verification code or setup not initiated
- `401` — Could not validate credentials
- `422` — Validation Error

## Catalogs

### `GET /catalogs`
List catalogs with pagination, visibility, and filtering

**Parametrai:**
- `limit` (`query`, pasirinktinis)
- `offset` (`query`, pasirinktinis)
- `name` (`query`, pasirinktinis)
- `mine` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "catalogs": [
    {
      "is_public": true,
      "video_count": 0,
      "annotation_count": 0
    }
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 25
  },
  "links": {
    "next": "/catalogs?limit=10&offset=10",
    "self": "/catalogs?limit=10&offset=0"
  }
}
```
- `422` — Validation Error

### `POST /catalogs`
Create a new catalog

**Užklausos pavyzdys (`application/json`):**
```json
{
  "name": "Linear Algebra",
  "description": "Essence of linear algebra and matrices.",
  "is_public": true,
  "user_id": 1
}
```

**Galimi rezultatai:**
- `201` — Catalog created successfully
```json
{
  "name": "Linear Algebra",
  "description": "Essence of linear algebra and matrices.",
  "is_public": true,
  "id": 1,
  "user_id": 1,
  "owner_username": "adomas",
  "video_count": 3,
  "annotation_count": 12,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "dashboard": "/catalogs/1/dashboard",
    "self": "/catalogs/1",
    "videos": "/catalogs/1/videos"
  }
}
```
- `403` — Forbidden: Insufficient role permissions
- `422` — Validation Error

### `GET /catalogs/{catalog_id}`
Get a catalog by ID

**Parametrai:**
- `catalog_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "name": "Linear Algebra",
  "description": "Essence of linear algebra and matrices.",
  "is_public": true,
  "id": 1,
  "user_id": 1,
  "owner_username": "adomas",
  "video_count": 3,
  "annotation_count": 12,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "dashboard": "/catalogs/1/dashboard",
    "self": "/catalogs/1",
    "videos": "/catalogs/1/videos"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog not found
- `422` — Validation Error

### `PUT /catalogs/{catalog_id}`
Replace a catalog by ID

**Parametrai:**
- `catalog_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "name": "Linear Algebra",
  "description": "Essence of linear algebra and matrices.",
  "is_public": true,
  "user_id": 1
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "name": "Linear Algebra",
  "description": "Essence of linear algebra and matrices.",
  "is_public": true,
  "id": 1,
  "user_id": 1,
  "owner_username": "adomas",
  "video_count": 3,
  "annotation_count": 12,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "dashboard": "/catalogs/1/dashboard",
    "self": "/catalogs/1",
    "videos": "/catalogs/1/videos"
  }
}
```
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog not found
- `422` — Validation Error

### `DELETE /catalogs/{catalog_id}`
Delete a catalog by ID

**Parametrai:**
- `catalog_id` (`path`, privalomas)

**Galimi rezultatai:**
- `204` — Successful Response
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog not found
- `422` — Validation Error

### `GET /catalogs/{catalog_id}/dashboard`
Get composite catalog dashboard

**Parametrai:**
- `catalog_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "catalog": {
    "name": "Linear Algebra",
    "description": "Essence of linear algebra and matrices.",
    "is_public": true,
    "id": 1,
    "user_id": 1,
    "owner_username": "adomas",
    "video_count": 3,
    "annotation_count": 12,
    "created_at": "string",
    "updated_at": "string",
    "links": {
      "dashboard": "/catalogs/1/dashboard",
      "self": "/catalogs/1",
      "videos": "/catalogs/1/videos"
    }
  },
  "stats": {
    "total_videos": 3,
    "total_annotations": 12
  },
  "recent_videos": [
    {}
  ],
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/dashboard"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog not found
- `422` — Validation Error

## Videos

### `GET /catalogs/{catalog_id}/videos`
List videos in a catalog with pagination and filtering

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `limit` (`query`, pasirinktinis)
- `offset` (`query`, pasirinktinis)
- `title` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "videos": [
    {
      "duration": 0.0
    }
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 25
  },
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos?limit=10&offset=0"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog not found
- `422` — Validation Error

### `POST /catalogs/{catalog_id}/videos`
Create a new video in a catalog

**Parametrai:**
- `catalog_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "title": "The determinant | Chapter 6, Essence of linear algebra",
  "url": "https://youtu.be/Ip3X9LOh2dk",
  "duration": 620.0,
  "description": "The determinant measures how much areas and volumes scale during a transformation."
}
```

**Galimi rezultatai:**
- `201` — Video created successfully
```json
{
  "title": "The determinant | Chapter 6, Essence of linear algebra",
  "url": "https://youtu.be/Ip3X9LOh2dk",
  "duration": 620.0,
  "description": "The determinant measures how much areas and volumes scale during a transformation.",
  "id": 1,
  "catalog_id": 1,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "annotations": "/catalogs/1/videos/1/annotations",
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1"
  }
}
```
- `401` — Could not validate credentials
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog not found
- `422` — Validation Error

### `GET /catalogs/{catalog_id}/videos/{video_id}`
Get a video by ID within a catalog

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "title": "The determinant | Chapter 6, Essence of linear algebra",
  "url": "https://youtu.be/Ip3X9LOh2dk",
  "duration": 620.0,
  "description": "The determinant measures how much areas and volumes scale during a transformation.",
  "id": 1,
  "catalog_id": 1,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "annotations": "/catalogs/1/videos/1/annotations",
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `PUT /catalogs/{catalog_id}/videos/{video_id}`
Replace a video by ID within a catalog

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "title": "The determinant | Chapter 6, Essence of linear algebra",
  "url": "https://youtu.be/Ip3X9LOh2dk",
  "duration": 620.0,
  "description": "The determinant measures how much areas and volumes scale during a transformation."
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "title": "The determinant | Chapter 6, Essence of linear algebra",
  "url": "https://youtu.be/Ip3X9LOh2dk",
  "duration": 620.0,
  "description": "The determinant measures how much areas and volumes scale during a transformation.",
  "id": 1,
  "catalog_id": 1,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "annotations": "/catalogs/1/videos/1/annotations",
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1"
  }
}
```
- `401` — Could not validate credentials
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `DELETE /catalogs/{catalog_id}/videos/{video_id}`
Delete a video by ID within a catalog

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Galimi rezultatai:**
- `204` — Successful Response
- `401` — Could not validate credentials
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog or video not found
- `422` — Validation Error

## Annotations

### `GET /catalogs/{catalog_id}/videos/{video_id}/annotations`
List annotations for a video with pagination and filtering

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)
- `limit` (`query`, pasirinktinis)
- `offset` (`query`, pasirinktinis)
- `text` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "annotations": [
    {}
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 25
  },
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/annotations?limit=10&offset=0",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `POST /catalogs/{catalog_id}/videos/{video_id}/annotations`
Create a new annotation for a video

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "text": "Understanding determinants as scaling factors",
  "from_dur": 0.0,
  "to_dur": 159.0
}
```

**Galimi rezultatai:**
- `201` — Annotation created successfully
```json
{
  "text": "Understanding determinants as scaling factors",
  "from_dur": 0.0,
  "to_dur": 159.0,
  "id": 1,
  "video_id": 1,
  "user_id": 1,
  "author_username": "adomas",
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/annotations/1",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `401` — Could not validate credentials
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `GET /catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}`
Get an annotation by ID

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)
- `annotation_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "text": "Understanding determinants as scaling factors",
  "from_dur": 0.0,
  "to_dur": 159.0,
  "id": 1,
  "video_id": 1,
  "user_id": 1,
  "author_username": "adomas",
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/annotations/1",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Annotation not found in scoped video
- `422` — Validation Error

### `PUT /catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}`
Replace an annotation by ID

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)
- `annotation_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "text": "Understanding determinants as scaling factors",
  "from_dur": 0.0,
  "to_dur": 159.0
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "text": "Understanding determinants as scaling factors",
  "from_dur": 0.0,
  "to_dur": 159.0,
  "id": 1,
  "video_id": 1,
  "user_id": 1,
  "author_username": "adomas",
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/annotations/1",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `403` — Forbidden: You do not own this annotation
- `404` — Annotation not found in scoped video
- `422` — Validation Error

### `DELETE /catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}`
Delete an annotation by ID

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)
- `annotation_id` (`path`, privalomas)

**Galimi rezultatai:**
- `204` — Successful Response
- `403` — Forbidden: You do not own this annotation
- `404` — Annotation not found in scoped video
- `422` — Validation Error

## Transcripts

### `GET /catalogs/{catalog_id}/videos/{video_id}/transcript`
Get transcript chunks for a video

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "catalog_id": 1,
  "video_id": 1,
  "chunks": [
    {}
  ],
  "raw_text": "[00:00] Intro to determinants and scaling factors.",
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/transcript",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `PUT /catalogs/{catalog_id}/videos/{video_id}/transcript`
Replace transcript chunks for a video from raw text or explicit chunks

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "raw_text": "[00:00] Intro to determinants.\n[01:15] Area scaling in 2D.",
  "chunks": []
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "catalog_id": 1,
  "video_id": 1,
  "chunks": [
    {}
  ],
  "raw_text": "[00:00] Intro to determinants and scaling factors.",
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/transcript",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `401` — Could not validate credentials
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `DELETE /catalogs/{catalog_id}/videos/{video_id}/transcript`
Delete all transcript chunks for a video

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Galimi rezultatai:**
- `204` — Successful Response
- `401` — Could not validate credentials
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog or video not found
- `422` — Validation Error

### `POST /catalogs/{catalog_id}/videos/{video_id}/transcript/fetch`
Auto-fetch YouTube transcript captions for a video

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `video_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "catalog_id": 1,
  "video_id": 1,
  "chunks": [
    {}
  ],
  "raw_text": "[00:00] Intro to determinants and scaling factors.",
  "links": {
    "catalog": "/catalogs/1",
    "self": "/catalogs/1/videos/1/transcript",
    "video": "/catalogs/1/videos/1"
  }
}
```
- `401` — Could not validate credentials
- `403` — Forbidden: You do not own this catalog
- `404` — Catalog or video not found
- `422` — Could not fetch YouTube captions automatically

## Search

### `GET /catalogs/{catalog_id}/search`
Semantic and keyword fallback search across transcripts and annotations in a catalog

**Parametrai:**
- `catalog_id` (`path`, privalomas)
- `q` (`query`, privalomas)
- `limit` (`query`, pasirinktinis)
- `source` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "catalog_id": 1,
  "query": "area scaling factor",
  "search_mode": "vector",
  "results": [
    {}
  ]
}
```
- `401` — Authentication required for private catalog
- `403` — Forbidden: You do not have access to this private catalog
- `404` — Catalog not found
- `422` — Validation Error

## Users

### `GET /users`
List users with pagination and filtering

**Parametrai:**
- `limit` (`query`, pasirinktinis)
- `offset` (`query`, pasirinktinis)
- `username` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "users": [
    {
      "role": "creator",
      "is_totp_enabled": false
    }
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 25
  },
  "links": {
    "self": "/users?limit=10&offset=0"
  }
}
```
- `422` — Validation Error

### `GET /users/{user_id}`
Get a user by ID

**Parametrai:**
- `user_id` (`path`, privalomas)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "username": "adomas",
  "email": "adomas@example.com",
  "role": "admin",
  "id": 1,
  "is_totp_enabled": false,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "self": "/users/1"
  }
}
```
- `404` — User not found
- `422` — Validation Error

### `PUT /users/{user_id}`
Replace a user by ID

**Parametrai:**
- `user_id` (`path`, privalomas)

**Užklausos pavyzdys (`application/json`):**
```json
{
  "username": "adomas",
  "email": "adomas@example.com",
  "role": "admin"
}
```

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "username": "adomas",
  "email": "adomas@example.com",
  "role": "admin",
  "id": 1,
  "is_totp_enabled": false,
  "created_at": "string",
  "updated_at": "string",
  "links": {
    "self": "/users/1"
  }
}
```
- `404` — User not found
- `409` — Username or email is already taken by another user
- `422` — Validation Error

### `DELETE /users/{user_id}`
Delete a user by ID

**Parametrai:**
- `user_id` (`path`, privalomas)

**Galimi rezultatai:**
- `204` — Successful Response
- `404` — User not found
- `422` — Validation Error

## Admin

### `GET /admin/videos`
Admin list of all videos across catalogs without N+1 queries

**Parametrai:**
- `limit` (`query`, pasirinktinis)
- `offset` (`query`, pasirinktinis)
- `q` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "videos": [
    {
      "annotation_count": 0
    }
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 25
  },
  "links": {}
}
```
- `422` — Validation Error

### `GET /admin/annotations`
Admin list of all annotations across catalogs without N+1 queries

**Parametrai:**
- `limit` (`query`, pasirinktinis)
- `offset` (`query`, pasirinktinis)
- `q` (`query`, pasirinktinis)

**Galimi rezultatai:**
- `200` — Successful Response
```json
{
  "annotations": [
    {}
  ],
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 25
  },
  "links": {}
}
```
- `422` — Validation Error

## System

### `GET /health`
Health check probe

**Galimi rezultatai:**
- `200` — Successful Response
