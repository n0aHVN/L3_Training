# Team conventions

## Category

- `functional`: a feature fails or gives an error
- `ui`: layout, wording or visual problem
- `performance`: correct result, but slow
- `security`: access or data is open to people who should not have it
- `data`: stored or displayed values are wrong or lost

## Severity

- `S1`: data loss, exposed accounts or data, or no customer can finish a core flow (login, checkout, payment)
- `S2`: a feature fails or misleads, but a workaround exists or only some users are affected
- `S3`: cosmetic or a small annoyance, and nobody is blocked

## Component

Format `surface/area`, both lowercase. The tracker assigns the owner from it.

- surface: `web`, `ios`, `android`, `api`, or `unknown` when the report does not say which app
- area: one of `cart`, `checkout`, `customers`, `dashboard`, `export`, `invoices`, `login`, `notifications`, `orders`, `profile`, `reports`, `search`, `settings`, `wishlist`

The area names the feature, not the button or the action: a broken coupon field on the cart page is `cart`.
