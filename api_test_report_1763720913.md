# API Testing Report - ReAnalytics Platform

**Test Date:** 2025-11-21 11:28:33
**Backend URL:** http://localhost:8002

## Test Summary
- **Total Tests:** 36
- **Passed:** 26 (72.2%)
- **Failed:** 10 (27.8%)

## API Availability (14/17 passed)
❌ GET /api/schema/
   - Status: 500
   - Response Time: 1.532s
✅ GET /api/docs/
   - Status: 200
   - Response Time: 0.102s
✅ GET /api/redoc/
   - Status: 200
   - Response Time: 0.011s
❌ POST /api/v1/auth/register/
   - Status: 404
   - Response Time: 0.014s
✅ POST /api/v1/auth/login/
   - Status: 400
   - Response Time: 0.007s
✅ GET /api/v1/customers/
   - Status: 401
   - Response Time: 0.009s
✅ GET /api/v1/agents/
   - Status: 401
   - Response Time: 0.008s
✅ GET /api/v1/transactions/
   - Status: 401
   - Response Time: 0.006s
✅ GET /api/v1/commissions/
   - Status: 401
   - Response Time: 0.008s
✅ GET /api/v1/products/
   - Status: 401
   - Response Time: 0.005s
✅ GET /api/v1/subscriptions/
   - Status: 401
   - Response Time: 0.007s
✅ GET /api/v1/referrals/
   - Status: 401
   - Response Time: 0.007s
✅ GET /api/v1/testimonials/
   - Status: 401
   - Response Time: 0.005s
❌ GET /api/v1/core/
   - Status: 404
   - Response Time: 0.013s
✅ GET /api/v1/schools/
   - Status: 401
   - Response Time: 0.004s
✅ GET /api/v1/geography/
   - Status: 401
   - Response Time: 0.011s
✅ GET /api/v1/reports/
   - Status: 401
   - Response Time: 0.010s

## Authentication (5/11 passed)
❌ User Registration - Valid Data
   - Status: 404, Response: <!DOCTYPE html>
<html lang="en">
<head>
  <meta http-equiv="content-type" content="text/html; charset=utf-8">
  <title>Page not found at /api/v1/auth/register/</title>
  <meta name="robots" content="NONE,NOARCHIVE">
  <style>
    html * { padding:0; margin:0; }
    body * { padding:10px 20px; }
    body * * { padding:0; }
    body { font-family: sans-serif; background:#eee; color:#000; }
    body > :where(header, main, footer) { border-bottom:1px solid #ddd; }
    h1 { font-weight:normal; margin-bottom:.4em; }
    h1 small { font-size:60%; color:#666; font-weight:normal; }
    table { border:none; border-collapse: collapse; width:100%; }
    td, th { vertical-align:top; padding:2px 3px; }
    th { width:12em; text-align:right; color:#666; padding-right:.5em; }
    #info { background:#f6f6f6; }
    #info ol { margin: 0.5em 4em; }
    #info ol li { font-family: monospace; }
    #summary { background: #ffc; }
    #explanation { background:#eee; border-bottom: 0px none; }
    pre.exception_value { font-family: sans-serif; color: #575757; font-size: 1.5em; margin: 10px 0 10px 0; }
  </style>
</head>
<body>
  <header id="summary">
    <h1>Page not found <small>(404)</small></h1>
    
    <table class="meta">
      <tr>
        <th scope="row">Request Method:</th>
        <td>POST</td>
      </tr>
      <tr>
        <th scope="row">Request URL:</th>
        <td>http://localhost:8002/api/v1/auth/register/</td>
      </tr>
      
    </table>
  </header>

  <main id="info">
    
      <p>
      Using the URLconf defined in <code>config.urls</code>,
      Django tried these URL patterns, in this order:
      </p>
      <ol>
        
          <li>
            
              <code>
                admin/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/schema/
                [name='schema']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/docs/
                [name='swagger-ui']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/redoc/
                [name='redoc']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                login/
                [name='token_obtain_pair']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                token/refresh/
                [name='token_refresh']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/$
                [name='user-list']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-list']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/change_password/$
                [name='user-change-password']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/change_password\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-change-password']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/logout/$
                [name='user-logout']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/logout\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-logout']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/me/$
                [name='user-me']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/me\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-me']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/(?P&lt;pk&gt;[^/.]+)/$
                [name='user-detail']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/(?P&lt;pk&gt;[^/.]+)\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-detail']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/(?P&lt;pk&gt;[^/.]+)/assign_role/$
                [name='user-assign-role']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/(?P&lt;pk&gt;[^/.]+)/assign_role\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-assign-role']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/(?P&lt;pk&gt;[^/.]+)/remove_role/$
                [name='user-remove-role']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^users/(?P&lt;pk&gt;[^/.]+)/remove_role\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-remove-role']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^roles/$
                [name='role-list']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^roles\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='role-list']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^roles/(?P&lt;pk&gt;[^/.]+)/$
                [name='role-detail']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^roles/(?P&lt;pk&gt;[^/.]+)\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='role-detail']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^user-roles/$
                [name='user-role-list']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^user-roles\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-role-list']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^user-roles/(?P&lt;pk&gt;[^/.]+)/$
                [name='user-role-detail']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^user-roles/(?P&lt;pk&gt;[^/.]+)\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='user-role-detail']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^$
                [name='api-root']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/auth/
                
              </code>
            
              <code>
                
                
              </code>
            
              <code>
                ^\.(?P&lt;format&gt;[a-z0-9]+)/?$
                [name='api-root']
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/agents/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/customers/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/schools/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/geography/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/products/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/subscriptions/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/transactions/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/commissions/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/referrals/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/testimonials/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/reports/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/quickbooks/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                api/v1/core/
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                ^media/(?P&lt;path&gt;.*)$
                
              </code>
            
          </li>
        
          <li>
            
              <code>
                ^static/(?P&lt;path&gt;.*)$
                
              </code>
            
          </li>
        
      </ol>
      <p>
        
          The current path, <code>api/v1/auth/register/</code>,
        
        didn’t match any of these.
      </p>
    
  </main>

  <footer id="explanation">
    <p>
      You’re seeing this error because you have <code>DEBUG = True</code> in
      your Django settings file. Change that to <code>False</code>, and Django
      will display a standard 404 page.
    </p>
  </footer>
</body>
</html>

   - Response Time: 0.011s
❌ User Registration - Duplicate Email
   - Status: 404, Should reject duplicate
   - Response Time: 0.011s
❌ User Registration - Weak Password
   - Status: 404, Should reject weak password
   - Response Time: 0.013s
❌ User Registration - Missing Fields
   - Status: 404, Should return 400
   - Response Time: 0.012s
❌ User Login - Correct Credentials
   - Status: 400, Has access token: False
   - Response Time: 0.009s
✅ User Login - Wrong Password
   - Status: 400, Should reject invalid credentials
   - Response Time: 0.005s
✅ User Login - Non-existent User
   - Status: 400, Should reject
   - Response Time: 0.008s
✅ Token Refresh - Invalid Token
   - Status: 401, Should reject
   - Response Time: 0.254s
✅ Protected Endpoint - No Token
   - Status: 401, Should deny access
   - Response Time: 0.004s
❌ Protected Endpoint - Valid Token
   - Status: 401
   - Response Time: 0.004s
✅ Protected Endpoint - Invalid Token
   - Status: 401, Should deny access
   - Response Time: 0.007s

## Permissions (4/4 passed)
✅ Anonymous Access Denied - /api/v1/customers/
   - Status: 401, Should deny access
   - Response Time: 0.006s
✅ Anonymous Access Denied - /api/v1/agents/
   - Status: 401, Should deny access
   - Response Time: 0.005s
✅ Anonymous Access Denied - /api/v1/transactions/
   - Status: 401, Should deny access
   - Response Time: 0.005s
✅ Anonymous Access Denied - /api/v1/commissions/
   - Status: 401, Should deny access
   - Response Time: 0.007s

## Error Handling (3/4 passed)
❌ 400 Bad Request - Invalid Input
   - Status: 401
   - Response Time: 0.008s
✅ 401 Unauthorized - No Token
   - Status: 401
   - Response Time: 0.006s
✅ 404 Not Found - Non-existent Resource
   - Status: 404
   - Response Time: 0.012s
✅ 405 Method Not Allowed
   - Status: 405
   - Response Time: 0.005s

## Critical Issues Found
- [Authentication] User Login - Correct Credentials: Status: 400, Has access token: False

## Test Data Created
- Users: 0
- Customers: 0
- Agents: 0
- Products: 0
- Transactions: 0

## Recommendations
1. Fix 10 failing tests before production deployment
3. Implement rate limiting for API protection
4. Add comprehensive logging for debugging
5. Set up monitoring and alerting