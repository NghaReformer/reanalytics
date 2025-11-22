# API BUGS TO FIX

## For: django-developer Agent

### BUG #3 - User Registration Endpoint Missing
**Priority**: HIGH
**File**: apps/authentication/urls.py
**Issue**: No registration endpoint at /api/v1/auth/register/
**Fix**: Add registration viewset or function-based view
**Test**: POST to /api/v1/auth/register/ should create user and return token

---

### BUG #4 - Product Creation Requires Undocumented Field
**Priority**: HIGH
**File**: apps/products/serializers.py
**Issue**: product_type field required but not in serializer metadata
**Fix Options**:
1. Make product_type optional with default='product'
2. Add to serializer help_text
3. Update API schema to show required
**Test**: POST product without product_type should work or give clear error

---

### BUG #5 - Schools ViewSet Not Registered
**Priority**: MEDIUM
**File**: apps/schools/urls.py
**Issue**: Empty router, no viewsets registered
**Fix**: Create SchoolViewSet and register in router
**Test**: GET /api/v1/schools/schools/ should return list

---

### BUG #7 - User Creation Requires Undocumented password_confirm
**Priority**: MEDIUM
**File**: apps/authentication/serializers.py
**Issue**: password_confirm required but not documented
**Fix Options**:
1. Make password_confirm optional for API calls
2. Add to serializer help_text
3. Only require for registration endpoint, not user creation
**Test**: POST user with only password (no confirm) should work from API

---

### BUG #8 - Agent Creation Inconsistency
**Priority**: MEDIUM
**File**: apps/agents/serializers.py
**Issue**: Agent requires user ID, but Customer auto-creates user
**Fix**: Consider adding nested user serializer or auto-creation
**Recommendation**: Match customer behavior for consistency
**Test**: POST agent with email/name should auto-create user

---

### BUG #9 - Customer Creation Returns None for ID
**Priority**: LOW
**File**: apps/customers/serializers.py or views.py
**Issue**: Customer created but response has "id": null
**Fix**: Check serializer is returning ID field correctly
**Test**: POST customer should return valid UUID in response

---

## For: backend-developer Agent

### BUG #6 - Multiple Missing ViewSets
**Priority**: HIGH

**Sub-bug 6a**: Referrals ViewSet Missing
**File**: apps/referrals/urls.py, apps/referrals/views.py
**Fix**: Create ReferralViewSet and register
**Test**: GET /api/v1/referrals/referrals/

**Sub-bug 6b**: Testimonials ViewSet Missing
**File**: apps/testimonials/urls.py, apps/testimonials/views.py
**Fix**: Create TestimonialViewSet and register
**Test**: GET /api/v1/testimonials/testimonials/

**Sub-bug 6c**: Commission Rules Missing
**File**: apps/commissions/urls.py, apps/commissions/views.py
**Fix**: Create CommissionRuleViewSet and register
**Test**: GET /api/v1/commissions/commission-rules/

**Sub-bug 6d**: Payment Methods Missing
**File**: apps/payments/urls.py, apps/payments/views.py
**Fix**: Create PaymentMethodViewSet and register
**Test**: GET /api/v1/payments/payment-methods/

**Sub-bug 6e**: Agent Payments Missing
**File**: apps/payments/urls.py, apps/payments/views.py
**Fix**: Create AgentPaymentViewSet and register
**Test**: GET /api/v1/payments/agent-payments/

---

## Verification Commands

After fixes, run these to verify:

```bash
# Test all endpoints return 200 or 401 (not 404)
curl http://localhost:7000/api/v1/auth/register/
curl http://localhost:7000/api/v1/schools/schools/ -H "Authorization: Bearer <token>"
curl http://localhost:7000/api/v1/referrals/referrals/ -H "Authorization: Bearer <token>"
curl http://localhost:7000/api/v1/testimonials/testimonials/ -H "Authorization: Bearer <token>"
curl http://localhost:7000/api/v1/commissions/commission-rules/ -H "Authorization: Bearer <token>"
curl http://localhost:7000/api/v1/payments/payment-methods/ -H "Authorization: Bearer <token>"
curl http://localhost:7000/api/v1/payments/agent-payments/ -H "Authorization: Bearer <token>"

# Test user registration
curl -X POST http://localhost:7000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"Test123!","first_name":"Test","last_name":"User"}'

# Test product creation
curl -X POST http://localhost:7000/api/v1/products/products/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","slug":"test","description":"Test"}'

# Run comprehensive test suite
python temporal_comprehensive_api_test.py
```

---

## Priority Order for Fixing

1. BUG #6 (HIGH) - Missing ViewSets - Blocks 5 feature areas
2. BUG #3 (HIGH) - User Registration - Blocks public signups
3. BUG #4 (HIGH) - Product Creation - API usability
4. BUG #5 (MEDIUM) - Schools - Feature access
5. BUG #7 (MEDIUM) - Password Confirm - API usability
6. BUG #8 (MEDIUM) - Agent Creation - Consistency
7. BUG #9 (LOW) - Customer ID - Minor issue
