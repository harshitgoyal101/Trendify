# Trendify Backend API

Basic Django + DRF backend for Trendify with JWT authentication.

## Base URL

`http://127.0.0.1:8000`

## 1) Get JWT access/refresh tokens

```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"dodo","password":"1234"}'
```

Save values from response:
- `access`
- `refresh`

## 2) Refresh access token

```bash
curl -X POST http://127.0.0.1:8000/api/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh":"<YOUR_REFRESH_TOKEN>"}'
```

## 3) Public read endpoints (no token required)

```bash
curl http://127.0.0.1:8000/api/categories/
curl "http://127.0.0.1:8000/api/products/?search=shirt&ordering=-created_at"
curl "http://127.0.0.1:8000/api/reviews/?product=1&ordering=-rating"
```

## 4) Authenticated write endpoints

Set token:

```bash
ACCESS_TOKEN="<YOUR_ACCESS_TOKEN>"
```

Create category:

```bash
curl -X POST http://127.0.0.1:8000/api/categories/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Men","slug":"men","description":"Menswear collection"}'
```

Create product:

```bash
curl -X POST http://127.0.0.1:8000/api/products/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"category":1,"name":"Black Hoodie","slug":"black-hoodie","description":"Fleece hoodie","price":"49.99","stock":20,"status":"active"}'
```

Create review (user auto-assigned from token):

```bash
curl -X POST http://127.0.0.1:8000/api/reviews/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"product":1,"rating":5,"comment":"Great quality"}'
```

Create order (user auto-assigned from token):

```bash
curl -X POST http://127.0.0.1:8000/api/orders/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"pending","shipping_address":"221B Baker Street","total_amount":"49.99"}'
```

Create order item:

```bash
curl -X POST http://127.0.0.1:8000/api/order-items/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"order":1,"product":1,"quantity":1,"unit_price":"49.99"}'
```

## 5) Ownership behavior

- Non-staff users can only see their own:
  - `/api/orders/`
  - `/api/order-items/`
- Staff users can see all orders and order items.
