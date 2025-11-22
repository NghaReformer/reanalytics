# New API Endpoints - Quick Reference

## Referrals App

### Referral Clicks
```bash
# List all referral clicks
GET /api/v1/referrals/referrals/

# Create referral click (admin only)
POST /api/v1/referrals/referrals/

# Get specific referral click
GET /api/v1/referrals/referrals/{id}/

# Update referral click (admin only)
PATCH /api/v1/referrals/referrals/{id}/

# Get my clicks (agent)
GET /api/v1/referrals/referrals/my-clicks/

# Get statistics (admin only)
GET /api/v1/referrals/referrals/stats/
```

### Referral Performance
```bash
# List performance metrics
GET /api/v1/referrals/performance/

# Get specific performance record
GET /api/v1/referrals/performance/{id}/

# Get my performance (agent)
GET /api/v1/referrals/performance/by-agent/
```

---

## Testimonials App

### Testimonials
```bash
# List all testimonials
GET /api/v1/testimonials/testimonials/

# Create testimonial (admin only)
POST /api/v1/testimonials/testimonials/

# Get specific testimonial
GET /api/v1/testimonials/testimonials/{id}/

# Update testimonial (admin only)
PATCH /api/v1/testimonials/testimonials/{id}/

# Approve testimonial (admin only)
POST /api/v1/testimonials/testimonials/{id}/approve/

# Reject testimonial (admin only)
POST /api/v1/testimonials/testimonials/{id}/reject/
Body: {"reason": "Reason for rejection"}

# Publish testimonial (admin only)
POST /api/v1/testimonials/testimonials/{id}/publish/

# Unpublish testimonial (admin only)
POST /api/v1/testimonials/testimonials/{id}/unpublish/

# Get featured testimonials
GET /api/v1/testimonials/testimonials/featured/

# Get all public testimonials
GET /api/v1/testimonials/testimonials/public/

# Get statistics (admin only)
GET /api/v1/testimonials/testimonials/stats/

# Increment view count
POST /api/v1/testimonials/testimonials/{id}/increment_view/

# Increment like count
POST /api/v1/testimonials/testimonials/{id}/increment_like/
```

### Testimonial Responses
```bash
# List all responses (admin only)
GET /api/v1/testimonials/responses/

# Create response (admin only)
POST /api/v1/testimonials/responses/

# Get specific response (admin only)
GET /api/v1/testimonials/responses/{id}/

# Update response (admin only)
PATCH /api/v1/testimonials/responses/{id}/

# Delete response (admin only)
DELETE /api/v1/testimonials/responses/{id}/
```

---

## Schools App

### Schools
```bash
# List all schools
GET /api/v1/schools/schools/

# Create school (admin only)
POST /api/v1/schools/schools/

# Get specific school
GET /api/v1/schools/schools/{id}/

# Update school (admin only)
PATCH /api/v1/schools/schools/{id}/

# Delete school (admin only)
DELETE /api/v1/schools/schools/{id}/
```

### Faculties
```bash
# List all faculties
GET /api/v1/schools/faculties/

# Create faculty (admin only)
POST /api/v1/schools/faculties/

# Get specific faculty
GET /api/v1/schools/faculties/{id}/

# Update faculty (admin only)
PATCH /api/v1/schools/faculties/{id}/

# Delete faculty (admin only)
DELETE /api/v1/schools/faculties/{id}/
```

### Specializations
```bash
# List all specializations
GET /api/v1/schools/specializations/

# Create specialization (admin only)
POST /api/v1/schools/specializations/

# Get specific specialization
GET /api/v1/schools/specializations/{id}/

# Update specialization (admin only)
PATCH /api/v1/schools/specializations/{id}/

# Delete specialization (admin only)
DELETE /api/v1/schools/specializations/{id}/
```

---

## Filtering Examples

### Referrals
```bash
# Filter by agent
GET /api/v1/referrals/referrals/?agent={agent_id}

# Filter by conversion status
GET /api/v1/referrals/referrals/?converted=true

# Filter by UTM source
GET /api/v1/referrals/referrals/?utm_source=facebook

# Search by city
GET /api/v1/referrals/referrals/?search=London
```

### Testimonials
```bash
# Filter by status
GET /api/v1/testimonials/testimonials/?status=published

# Filter by rating
GET /api/v1/testimonials/testimonials/?rating=5

# Filter featured only
GET /api/v1/testimonials/testimonials/?is_featured=true

# Search by content
GET /api/v1/testimonials/testimonials/?search=excellent
```

### Schools
```bash
# Filter by school type
GET /api/v1/schools/schools/?school_type=university

# Filter by country
GET /api/v1/schools/schools/?country={country_id}

# Filter active only
GET /api/v1/schools/schools/?is_active=true

# Search by name
GET /api/v1/schools/schools/?search=harvard
```

---

## Pagination

All list endpoints support pagination:
```bash
# Default page size (usually 20-50 items)
GET /api/v1/referrals/referrals/

# Get specific page
GET /api/v1/referrals/referrals/?page=2

# Custom page size (if supported)
GET /api/v1/referrals/referrals/?page_size=100
```

---

## Ordering

```bash
# Order by created date (ascending)
GET /api/v1/referrals/referrals/?ordering=clicked_at

# Order by created date (descending)
GET /api/v1/referrals/referrals/?ordering=-clicked_at

# Order by rating
GET /api/v1/testimonials/testimonials/?ordering=-rating
```

---

## Authentication

All endpoints require authentication via Bearer token:

```bash
curl -X GET http://localhost:7000/api/v1/referrals/referrals/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## Response Format

All list endpoints return paginated responses:
```json
{
  "count": 100,
  "next": "http://localhost:7000/api/v1/referrals/referrals/?page=2",
  "previous": null,
  "results": [...]
}
```

Detail endpoints return single objects:
```json
{
  "id": "uuid",
  "field1": "value1",
  ...
}
```

---

## Error Responses

### 401 Unauthorized
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### 403 Forbidden
```json
{
  "detail": "You do not have permission to perform this action."
}
```

### 404 Not Found
```json
{
  "detail": "Not found."
}
```

### 400 Bad Request
```json
{
  "field_name": ["Error message"],
  ...
}
```

---

Generated: 2025-01-22
