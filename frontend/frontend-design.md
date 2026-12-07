# FRONTEND_DESIGN_INSTRUCTIONS.md

# Frontend Redesign – Intelligence Designed To Evolve

## 1. Objective

Redesign the existing frontend into a premium, minimal, full-viewport AI platform landing page.

The current frontend has already been implemented using **React + Tailwind CSS**, but its visual quality and layout do not match the intended design.

Your task is to improve the existing implementation to closely match the design specification below.

**This is a frontend redesign, NOT a project rebuild.**

### Mandatory rules

1. Continue using the existing React application.
2. Continue using Tailwind CSS.
3. Do not convert the application into static HTML/CSS/vanilla JavaScript.
4. Do not introduce another frontend framework.
5. Do not unnecessarily replace existing dependencies.
6. Preserve existing application functionality, routes, authentication, API integrations, and backend communication.
7. Preserve reusable components wherever practical.
8. Do not remove existing working features just to achieve the visual design.
9. Do not create duplicate implementations of existing functionality.
10. Do not modify backend code or database architecture as part of this task.

First inspect the entire existing frontend structure before making changes.

---

## 2. First: Inspect the Existing Project

Before writing code, inspect:

- `package.json`
- Existing React entry point
- Application routing
- Existing pages and layouts
- Components directory
- Tailwind configuration
- Global CSS
- Existing asset directories
- Authentication implementation
- API service files
- Existing environment variable usage
- Existing responsive behavior

Identify which components can be reused, modified, or replaced.

Do not assume that the project has a particular folder structure. Follow the existing conventions.

### Important

The landing page must integrate with the existing application.

For example:

- Get Started must navigate to the appropriate existing registration or onboarding flow.
- Sign in must navigate to the existing login page.
- Product, Case Studies, and Contact must use existing routes or relevant sections.
- Do not create fake buttons or nonfunctional navigation.
- Do not replace actual authentication with dummy UI.

If a destination does not exist, identify it before implementing navigation. Do not invent backend functionality.

---

# 3. Design Direction

The design should communicate:

- Enterprise-grade AI infrastructure
- Intelligence and automation
- Premium technology branding
- Minimalism
- Precision
- Reliability
- Modern AI platform positioning

### Visual references

The final design should feel like a premium AI infrastructure or enterprise technology website.

Use:

- Pure black background
- Full-screen cinematic video
- White typography
- Retro dot-matrix display typography
- Minimal navigation
- Soft shadows
- Subtle entrance animations
- Carefully balanced spacing

Avoid:

- Excessive gradients
- Colorful backgrounds
- Glassmorphism everywhere
- Excessive borders
- Unnecessary cards
- Large decorative illustrations
- Generic SaaS dashboard styling
- Unnecessary animations
- Oversized buttons
- Random accent colors

The landing page should be one cohesive composition, not a collection of independent cards.

---

# 4. Required Page Composition

The landing page must fit within a single viewport.

Use three primary vertical regions:

1. Header
2. Hero
3. Statistics footer

The background video must cover the entire viewport behind all three regions.

### Layout requirements

- Main background: `#000000`
- Minimum height: `100vh`
- Support `100dvh`
- Body overflow: hidden on the landing page
- Main container: flex column
- Header: fixed-size/shrink-0 region
- Hero: flexible centered region
- Statistics: fixed-size/shrink-0 region
- Content must remain vertically balanced.
- No unnecessary vertical scrolling on the landing page.

Use the existing React page/component structure to achieve this.

Suggested component organization (adapt to existing project conventions):

```text
LandingPage
├── BackgroundVideo
├── Header
│   ├── Logo
│   ├── DesktopNavigation
│   ├── SignInButton
│   └── MobileMenu
├── HeroSection
│   ├── TrustIndicator
│   ├── HeroHeadline
│   ├── HeroDescription
│   └── GetStartedButton
└── StatisticsFooter
    └── StatisticItem
```

These are logical component boundaries, not mandatory filenames.

---

# 5. Background Video

Use the following exact video URL:

```text
https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260809_012548_ef22562c-c0ae-4816-ad9d-f8922af4e6a7.mp4
```

### Implementation

Use a React video element:

```jsx
<video className="bg-video" autoPlay muted loop playsInline aria-hidden="true">
  <source
    src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260809_012548_ef22562c-c0ae-4816-ad9d-f8922af4e6a7.mp4"
    type="video/mp4"
  />
</video>
```

### CSS requirements

```css
.bg {
  position: absolute;
  inset: 0;
  background: #000;
  overflow: hidden;
}

.bg-video {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  pointer-events: none;
  z-index: 0;
}
```

All page content must appear above the video using appropriate stacking contexts.

Do not use the video as a normal inline image.

Do not replace the video with a gradient, static image, or different video.

Ensure that the video does not interfere with clicks or navigation.

---

# 6. Typography and Fonts

Use the following exact font configuration.

## 6.1 Inter – UI font

Google Fonts:

```text
https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap
```

Font stack:

```css
--font-sans: "Inter", "Segoe UI", system-ui, sans-serif;
```

Use Inter for:

- Navigation
- Buttons
- Description
- Statistics values
- Statistics labels
- Trust indicator

## 6.2 BubbledotICG-FinePos – Display font

Load from OnlineWebFonts CDN:

```html
<link
  href="https://db.onlinewebfonts.com/c/8cb707a9b8a73f8a7403336b861c3074?family=BubbledotICG-FinePos"
  rel="stylesheet"
/>
```

Font family:

```css
"BubbledotICG-FinePos"
```

Use it for:

- Main headline
- Statistics symbols

**Important:** This exact CDN font is the primary display font.

Do not substitute it with a locally downloaded Bubbledot font.

## 6.3 Geist Pixel Circle – Fallback

Existing local asset:

```text
fonts/GeistPixel-Circle.woff2
```

Register it:

```css
@font-face {
  font-family: "Geist Pixel Circle";
  src: url("/fonts/GeistPixel-Circle.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}
```

Display stack:

```css
--font-display: "BubbledotICG-FinePos", "Geist Pixel Circle", monospace;
```

Do not change the font stack.

## 6.4 Font Awesome 6.5.2

Load:

```text
https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css
```

Integrity:

```text
sha512-SnH5WK+bZxgPHs44uWIX+LLJAJ9/2PkPKZ5QiAj6Ta86w+fsb2TkcmfRyVX3pBnMFcV7oQPJkl9QevSCWr3W6A==
```

Use Font Awesome brands for the trust indicator.

---

# 7. CSS Design Tokens

Preserve these exact design variables in the existing global stylesheet or an appropriate design-token file.

```css
:root {
  --bg: #000000;
  --text: #ffffff;
  --muted: #8e8e8e;
  --nav-text: #2e2e2e;
  --pill-dark: #28282a;
  --sign-in-text: #c8c8c8;

  --nav-shadow: 0 4px 14px rgba(0, 0, 0, 0.16);

  --trust-bg: #28282a;
  --trust-border: rgba(255, 255, 255, 0.4);
  --trust-text: #c4c2c3;

  --font-sans: "Inter", "Segoe UI", system-ui, sans-serif;

  --font-display: "BubbledotICG-FinePos", "Geist Pixel Circle", monospace;
}
```

Use these variables consistently instead of repeatedly hardcoding colors.

Tailwind utilities can be used alongside custom CSS where necessary.

Do not force complicated typography or animation effects into excessively long Tailwind class strings. Reusable component classes are acceptable.

---

# 8. Header Design

The desktop header should be horizontally centered.

Maximum width: `720px`.

Layout:

```text
       [LOGO] [ Home | Product | Case Studies | Contact ] [Sign in]
```

## 8.1 Logo

Asset:

```text
assets/logo.webp
```

Requirements:

- Circular white button
- Background: `#ffffff`
- Border radius: `50%`
- Size: `clamp(40px, 4.4vw, 46px)`
- Soft shadow using `--nav-shadow`
- Image centered using CSS Grid
- Image width and height: 72% of the button
- Image object-fit: contain
- Hover scale: `1.04`

The logo must be an actual image asset, not text or a replacement icon.

Use the existing asset path and configure the image according to the actual Vite/React or application asset conventions.

## 8.2 Desktop Navigation

White pill navigation.

Requirements:

- Background: white
- Height: `clamp(44px, 5.2vw, 48px)`
- Maximum width: `430px`
- Flex: 1
- Padding: `4px 8px`
- Border radius: `999px`
- Shadow: `--nav-shadow`

Links:

1. Home
2. Product
3. Case Studies
4. Contact

Typography:

- Inter 500
- Size: `clamp(13px, 1.4vw, 15px)`
- Letter spacing: `-0.01em`
- Color: `#2e2e2e`

States:

- Default opacity: `0.5`
- Hover opacity: `0.75`
- Active opacity: `1`

### Active indicator

Use three black 3px dots underneath the active link.

Implement using `::after` and box-shadow offsets:

```css
box-shadow:
  -5px 0 #000,
  5px 0 #000;
```

Position the indicator 5px from the bottom.

The active navigation item should reflect the current application route where applicable.

## 8.3 Sign In

Dark pill:

- Background: `#28282a`
- Text: `#c8c8c8`
- Same height as navigation
- Border radius: `999px`
- Soft shadow: `--nav-shadow`

Hover:

- Background: `#323234`
- Text: white
- Translate Y: `-1px`

Connect it to the existing login route.

## 8.4 Header Entrance Animation

Use:

```css
animation: slideDown 0.7s cubic-bezier(0.22, 1, 0.36, 1) both;
```

Initial:

- Opacity 0
- Translate Y -18px

Final:

- Opacity 1
- Translate Y 0

---

# 9. Hero Section

The hero is the primary visual focus.

It must be centered horizontally and vertically in the available space.

Maximum width: `900px`.

Text alignment: center.

The composition must follow this exact order:

```text
             [Trust Indicator]

               Intelligence
             Designed To Evolve

      Build applications that reason, adapt and
       collaborate using a modular AI platform
               designed for production.

                [Get Started]
```

Do not add extra headings, cards, badges, illustrations, or unnecessary sections.

## 9.1 Trust Indicator

Exact text:

```text
Trusted by 2000+ Enterprises
```

The trust row contains three overlapping avatar rings and one text pill.

### Avatar dimensions

```css
--trust-size: clamp(36px, 4.5vw, 42px);
```

At viewport widths of 420px or below:

```css
--trust-size: 34px;
```

### Avatar ring design

Each avatar must have:

- Outer background: `#28282a`
- Border: `1px solid rgba(255,255,255,0.4)`
- Padding: `5px`
- Circular shape

Inside each ring, create a smaller white circular background.

The icon must be black (`#111`).

Do not make the entire outer avatar white.

### Icons

Use:

```text
fa-brands fa-microsoft
fa-brands fa-amazon
fa-brands fa-google
```

Icon size:

```css
font-size: calc(var(--trust-size) * 0.34);
```

### Overlap

Each subsequent avatar:

```css
margin-left: calc(var(--trust-size) * -0.42);
```

Z-index order:

- First: 1
- Second: 2
- Third: 4

Hover movement:

- First avatar: -2px
- Second avatar: -4px
- Third avatar: -2px

Transition duration: `0.35s`.

### Trust text pill

- Same height as avatars
- Background: `#28282a`
- Border: `1px solid rgba(255,255,255,0.4)`
- Border radius: `999px`
- Left margin: `-0.42 * trust-size`
- Left padding: `0.58 * trust-size`

Typography:

- Inter 500
- Color: `#c4c2c3`
- Size: `clamp(12px, 1.4vw, 13.5px)`
- Mobile: 12px

Bottom spacing:

```css
margin-bottom: clamp(16px, 2.5vh, 26px);
```

Entrance delay: `0.05s`.

---

# 10. Hero Headline

Exact text:

```text
Intelligence
Designed To Evolve
```

Use two separate block-level spans.

Requirements:

- Font: `var(--font-display)`
- Solid white
- No gradient
- No shimmer
- No LED scanning effect
- No animated color transitions
- Text centered
- White-space: nowrap
- Overflow hidden
- Line-height: 1.12

Desktop font size:

```css
clamp(28px, 6.2vw, 80px)
```

Desktop letter spacing:

```css
-0.04em
```

At 720px or below:

```css
letter-spacing: -0.08em;
line-height: 1.05;
```

At 420px or below:

```css
letter-spacing: -0.09em;
line-height: 1.04;
```

### Animation

Each headline line must animate separately.

Animation:

```css
headlineFade 0.85s cubic-bezier(0.22, 1, 0.36, 1)
```

Initial:

- Opacity: 0
- Translate Y: 14px

Final:

- Opacity: 1
- Translate Y: 0

Delays:

- First line: `0.12s`
- Second line: `0.3s`

The parent headline wrapper must not have its own reveal animation.

---

# 11. Hero Description

Exact copy:

```text
Build applications that reason, adapt and collaborate using a modular
AI platform designed for production.
```

Do not rewrite or shorten the copy.

Requirements:

- Maximum width: `min(500px, 92%)`
- Color: `#d0d0d0`
- Opacity: `0.8`
- Font weight: 400
- Line height: 1.55

Font size:

```css
clamp(
  calc(13.5px + 2pt),
  calc(1.55vw + 2pt),
  calc(16.5px + 2pt)
)
```

Entrance animation delay:

```css
--d: 0.28s;
```

Keep the description visually balanced below the headline.

---

# 12. Get Started CTA

Exact text:

```text
Get Started
```

Design:

- White pill button
- Black text
- Inter 600
- Font size: `clamp(13.5px, 1.5vw, 14.5px)`
- Border radius: `999px`

Padding:

```css
clamp(11px, 1.6vh, 13px)
clamp(22px, 3vw, 28px)
```

Initial shadow:

```css
0 0 0 1px rgba(255,255,255,0.15),
0 0 22px rgba(255,255,255,0.32),
0 0 44px rgba(255,255,255,0.12)
```

Hover:

- Translate Y: -2px
- Scale: 1.02
- Stronger white glow

Entrance animation:

Use `revealPulse`, not the regular reveal animation.

Delay:

```css
--d: 0.4s;
```

Connect to the existing onboarding/registration route.

---

# 13. Statistics Footer

The footer contains exactly four metrics.

Maximum width: `920px`.

Desktop layout:

```text
[ < 120ms ]    [ % 99.99% ]    [ * 24/7 ]    [ # 2.4M ]
Inference Time  Platform Uptime  Autonomous Runtime  Context Windows
```

Use a four-column CSS grid.

Each statistic should be a reusable React component.

### Exact metric configuration

| Icon | Target | Suffix | Decimals | Label              |
| ---- | -----: | ------ | -------: | ------------------ |
| `<`  |    120 | ms     |        0 | Inference Time     |
| `%`  |  99.99 | %      |        2 | Platform Uptime    |
| `*`  |     24 | /7     |        0 | Autonomous Runtime |
| `#`  |    2.4 | M      |        1 | Context Windows    |

### Icon

- Font: BubbledotICG-FinePos
- Color: white
- Size: `clamp(22px, 3vw, 33px)`

### Value

- Font: Inter
- Color: white
- Size: `clamp(18px, 2.2vw, 26px)`
- Letter spacing: `-0.025em`
- Font variant: tabular numerals

### Label

- Color: `#8e8e8e`
- Size: `clamp(11px, 1.2vw, 12.5px)`

### Count-up animation

Implement the counter using React-compatible JavaScript.

Use:

- `IntersectionObserver`
- Threshold: `0.25`
- Ease-out cubic
- Duration: `1500 + i * 80` milliseconds
- Start offset: `480 + i * 90` milliseconds
- Run once only

Use a proper React lifecycle implementation with cleanup.

Do not create uncontrolled animation loops that continue after component unmount.

Use `requestAnimationFrame` where appropriate.

The values must finish at their exact targets.

Stagger delays:

| Metric             | Delay |
| ------------------ | ----: |
| Inference Time     | 0.50s |
| Platform Uptime    | 0.58s |
| Autonomous Runtime | 0.66s |
| Context Windows    | 0.74s |

### Mobile

At 720px and below:

```css
grid-template-columns: repeat(2, minmax(0, 1fr));
```

Maintain balanced spacing and alignment.

---

# 14. Shared Entrance Animations

Create reusable animation classes.

All `.anim` elements should initially have:

```css
opacity: 0;
transform: translateY(22px) scale(0.98);
filter: blur(6px);
```

Animation:

```css
reveal 0.85s cubic-bezier(0.22, 1, 0.36, 1) forwards;
```

Use the custom CSS variable:

```css
--d
```

to control animation delays.

Implement the following animations:

- `slideDown`
- `reveal`
- `revealPulse`
- `headlineFade`
- `overlayIn`
- `menuIn`
- `linkIn`

Ensure animations do not cause layout shifts.

### Reduced motion

Respect:

```css
@media (prefers-reduced-motion: reduce);
```

Disable entrance and hover animations where appropriate.

All content must immediately appear in its final state.

The headline must remain solid white.

Do not leave content invisible when animations are disabled.

---

# 15. Mobile Navigation

Breakpoint:

```css
@media (max-width: 720px);
```

Hide:

- Desktop navigation pill
- Desktop Sign In button

Header layout:

```text
[LOGO]                                      [☰]
```

### Mobile Logo

- Width: 48px
- Height: 48px
- Same circular white logo design

### Burger Button

- Size: 48px × 48px
- Circular
- Background: `#28282a`
- Three white bars
- Bar dimensions: 18px × 1.5px

### Open state

When the menu opens:

- Button background becomes white.
- Bars become black.
- Top bar translates Y by -6.5px and rotates 45 degrees.
- Bottom bar translates Y by 6.5px and rotates -45 degrees.
- Middle bar disappears.

### Overlay

- Fixed full-screen
- Background: `rgba(0,0,0,0.62)`
- Backdrop blur: 6px
- Animation: `overlayIn 0.28s`

### Menu sheet

- White background
- Centered below header
- Border radius: 28px
- Padding: `22px 18px 20px`
- Shadow: `0 20px 60px rgba(0,0,0,0.45)`
- Animation: `menuIn 0.38s`

Menu items:

1. Home
2. Product
3. Case Studies
4. Contact
5. Sign In

The Sign In button must span the available menu width.

Links should use staggered `linkIn` animations.

Active navigation item must show three black dots at the bottom, positioned 8px from the bottom.

### Functional requirements

Implement the mobile menu with React state.

The burger must:

- Toggle the menu.
- Update `aria-expanded`.
- Update its accessible label.
- Open and close the overlay.
- Close on overlay click.
- Close on Escape.
- Close after clicking a navigation link.
- Close when the viewport changes above 720px.

Use appropriate `hidden` behavior and maintain:

```text
body.menu-open
```

while the menu is open.

Remove the class when the menu closes.

Clean up event listeners and resize observers appropriately.

Ensure the overlay is above the video but below the menu sheet.

---

# 16. Responsive Design Requirements

The design must be tested at the following viewport widths:

| Device           |  Width |
| ---------------- | -----: |
| Large desktop    | 1920px |
| Standard desktop | 1440px |
| Laptop           | 1366px |
| Tablet           | 1024px |
| Small tablet     |  768px |
| Mobile           |  720px |
| Mobile           |  390px |
| Small mobile     |  360px |

### Desktop

- Centered navigation
- Full four-column statistics
- Headline uses desktop typography
- Hero vertically centered

### Tablet

- Navigation remains usable above 720px
- Typography scales fluidly
- Statistics maintain four columns until the 720px breakpoint

### Mobile (720px and below)

- Mobile navigation
- Two-column statistics
- Reduced headline letter spacing
- Properly sized trust indicator
- No horizontal scrolling

### Small mobile (420px and below)

- Trust size: 34px
- Headline letter spacing: -0.09em
- Headline line height: 1.04
- Ensure both headline lines fit without clipping important letters.

### Short screens (700px height or below)

Tighten hero spacing.

Do not allow the statistics footer to overlap the CTA.

Do not introduce unnecessary scrolling to solve spacing problems.

---

# 17. React Implementation Standards

This project already uses React.

Follow these rules:

1. Use functional React components.
2. Use hooks only where required.
3. Use `useEffect` with proper cleanup.
4. Use React state for mobile navigation.
5. Use reusable components for repeated UI.
6. Keep data/configuration separate from presentation where practical.
7. Avoid unnecessary state.
8. Avoid unnecessary re-renders.
9. Avoid direct DOM manipulation for normal React UI updates.
10. Do not use jQuery.
11. Do not introduce a second styling framework.
12. Do not use inline styles for everything.
13. Do not put the entire page inside one enormous component.
14. Do not duplicate CSS across components unnecessarily.

Use Tailwind for standard layout and utility styling.

Use custom CSS for:

- Font-face definitions
- Video positioning
- Complex pseudo-elements
- Keyframe animations
- Responsive typography
- Navigation indicators
- Specialized trust avatar styling

Do not remove Tailwind just because custom CSS is needed.

---

# 18. Performance and Accessibility

The page should load quickly and remain responsive.

Requirements:

- Video must be muted and autoplay-compatible.
- Video must not block interactions.
- Avoid unnecessary external JavaScript libraries.
- Avoid large animation libraries for simple CSS animations.
- Use appropriate image sizing.
- Provide accessible button labels.
- Provide meaningful navigation semantics.
- Maintain visible focus states.
- Use semantic HTML elements.
- Respect reduced-motion preferences.
- Prevent background scrolling when the mobile menu is open.
- Avoid console errors and React warnings.

If the video cannot autoplay due to browser restrictions, the rest of the landing page must remain fully functional.

---

# 19. Files and Asset Management

Existing assets:

```text
assets/logo.webp
fonts/GeistPixel-Circle.woff2
```

Use these exact assets.

Do not:

- Replace the logo with a text logo.
- Download a different logo.
- Use a random brand icon.
- Replace the specified display font with another font.
- Introduce unnecessary local font files.

The project must continue using its existing asset handling conventions.

The specified CloudFront URL must be used for the video.

---

# 20. What Must NOT Change

This is particularly important.

The redesign must not break existing application behavior.

Do not change:

- Backend API contracts
- Authentication logic
- API endpoints
- Existing route definitions
- Environment variable names
- Existing registration functionality
- Existing login functionality
- Existing application state management
- Existing data-fetching mechanisms
- Existing integrations

Do not replace functional pages with static mockups.

Do not remove features simply because they are not visible in the landing page.

If an existing feature needs a visual adjustment, preserve its behavior and modify its presentation only.

---

# 21. Implementation Workflow

Follow this order.

### Phase 1 – Project audit

- Inspect the existing React project.
- Identify the current landing page.
- Understand routing and authentication.
- Identify reusable components.
- Identify existing styling conflicts.
- Identify missing assets.

### Phase 2 – Design implementation

Implement in this order:

1. Global fonts and CSS variables.
2. Full-viewport video background.
3. Main page layout.
4. Header and logo.
5. Desktop navigation.
6. Mobile navigation.
7. Trust indicator.
8. Headline.
9. Description.
10. CTA.
11. Statistics footer.
12. Animations.

### Phase 3 – Integration

- Connect navigation to existing routes.
- Connect Sign In to existing authentication.
- Connect Get Started to the existing registration/onboarding flow.
- Preserve all existing integrations.

### Phase 4 – Responsive testing

Test desktop, tablet, and mobile.

Pay special attention to:

- Headline clipping
- Navigation alignment
- Logo sizing
- Trust indicator overlap
- Video cropping
- CTA placement
- Statistics footer positioning
- Mobile menu layering
- Short viewport heights

### Phase 5 – Final verification

Run the existing project commands.

At minimum:

```bash
npm run build
```

Also run the existing lint or test scripts if available.

Resolve:

- Build errors
- React warnings
- Missing assets
- Broken routes
- CSS conflicts
- Horizontal overflow
- Mobile menu issues

Do not claim the redesign is complete until the application builds successfully.

---

# 22. Visual Quality Acceptance Criteria

The implementation is considered complete only when the following conditions are satisfied.

| Requirement            | Expected result                                       |
| ---------------------- | ----------------------------------------------------- |
| Background             | Exact CloudFront looping video                        |
| Main background        | Pure black                                            |
| Logo                   | Actual circular white logo                            |
| Navigation             | White centered pill                                   |
| Sign In                | Dark pill on desktop                                  |
| Trust indicator        | Three overlapping dark rings with white inner circles |
| Trust icons            | Microsoft, Amazon, Google                             |
| Headline               | Exact two lines in Bubbledot display font             |
| Headline color         | Solid white                                           |
| Description            | Exact specified copy                                  |
| CTA                    | White glowing pill                                    |
| Statistics             | Exactly four specified metrics                        |
| Desktop statistics     | Four columns                                          |
| Mobile statistics      | Two columns                                           |
| Mobile menu            | Functional animated overlay                           |
| Animations             | Subtle staggered entrance                             |
| Responsiveness         | Desktop, tablet, mobile                               |
| Existing functionality | Preserved                                             |
| Framework              | Existing React + Tailwind                             |

---

# 23. Final Instructions to the Coding Agent

Do not rush into modifying files.

First understand how the existing application works.

Then redesign the frontend while respecting its architecture.

**Visual accuracy is the primary objective, but functional preservation is mandatory.**

The final result should look like a professionally designed enterprise AI platform landing page, with the exact black cinematic background, retro dot-matrix headline, minimalist navigation, trust indicator, CTA, and statistics footer described in this document.

Do not make creative deviations from the supplied design specification.

Do not add features that were not requested.

Do not simplify the design into a generic SaaS landing page.

Do not replace the existing application with a standalone mockup.

When finished, provide a concise implementation report containing:

1. Files inspected.
2. Files created or modified.
3. Components reused or redesigned.
4. Existing functionality preserved.
5. Responsive behavior implemented.
6. Build and test results.
7. Any remaining issues or missing assets.

**Definition of done: The existing React + Tailwind application runs successfully and its landing page visually matches this specification across desktop and mobile without breaking existing application functionality.**
