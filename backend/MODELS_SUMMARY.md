# ReAnalytics & Consulting - Django Backend Models Summary

## Completed Models

### 1. Users App (apps/users/models.py)
- User (Custom user model with email authentication)
- Role
- UserRole

### 2. Geography App (apps/geography/models.py)
- Country
- Region (hierarchical)

### 3. Schools App (apps/schools/models.py)
- School
- SchoolFaculty
- Specialization

### 4. Agents App (apps/agents/models.py)
- Agent
- AgentRelationship

### 5. Products App (apps/products/models.py)
- ProductCategory
- Product
- ProductPrice (SCD Type 2)

### 6. Customers App (apps/customers/models.py)
- Customer
- CustomerLocation
- CustomerSatisfaction

## Remaining Models to Create

### 7. Subscriptions App
Models needed:
- Subscription

### 8. Transactions App (CRITICAL)
Models needed:
- Transaction (WITH transaction-based commission rates)
  - commission_level_1_rate
  - commission_level_2_rate
  - commission_level_3_rate
  - commission_level_4_rate
  - commission_level_5_rate
  - commission_config_source
  - commission_config_snapshot

### 9. Commissions App (CRITICAL)
Models needed:
- CommissionConfigGlobal (SCD Type 2)
- CommissionConfigAgent (SCD Type 2)
- Commission
- CommissionPayment
- CommissionPaymentItem

### 10. Referrals App
Models needed:
- ReferralClick

### 11. Testimonials App
Models needed:
- Testimonial

### 12. Reports App
Models needed:
- FactAgentPerformanceDaily
- DimDate

### 13. QuickBooks App
Models needed:
- QuickBooksConnection
- QuickBooksSyncLog

### 14. Core App
Models needed:
- SystemBranding
- SystemConfig
- EmailTemplate

## Next Steps

1. Complete remaining models
2. Create URL patterns for each app
3. Create basic serializers
4. Create management commands:
   - seed_branding
   - seed_commission_config
5. Run migrations
6. Test with Docker Compose

## Key Features Implemented

- Custom User model with email authentication
- Multi-level agent relationships
- Hierarchical geography (countries → regions)
- Schools with faculties and specializations
- Customers with full profile tracking
- Product catalog with SCD Type 2 pricing
- Ready for commission system integration

## Critical Implementation Notes

1. **Transaction Model**: Must include transaction-based commission rates that are populated when the transaction is created and used for all commission calculations.

2. **Commission Config**: Uses SCD Type 2 for both global and agent-specific rates to maintain historical accuracy.

3. **Customer Model**: Separate from User model - customers can exist without user accounts.

4. **All models use proper indexing** for performance optimization.

5. **UUID primary keys** used for sensitive tables (users, agents, customers, transactions).

6. **Timestamps** on all models for audit trails.
