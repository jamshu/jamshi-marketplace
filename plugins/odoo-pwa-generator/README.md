# Odoo PWA Generator

A Claude Code plugin for generating offline-first Progressive Web Apps with Odoo Studio backend integration.

## 🚀 Features

- **Quick Project Generation**: Create complete PWA projects in minutes
- **Offline-First Architecture**: Smart caching with localStorage and IndexedDB
- **Auto-Sync**: Background synchronization with Odoo every 3 minutes
- **Multi-Framework**: Support for SvelteKit, React, and Vue (SvelteKit primary)
- **PWA-Ready**: Service workers, manifest, and installable apps
- **Production-Ready**: Deployment configs for Vercel, GitHub Pages, Cloudflare

## 📦 Installation

### For Claude Code CLI

```bash
# Clone this repository
git clone https://github.com/jamshid/odoo-pwa-generator.git

# Link as a local plugin (for development)
cd odoo-pwa-generator

# Or install from marketplace (when published)
claude plugin install odoo-pwa-generator
```

## 🎯 Skills Included

### 1. **create-odoo-pwa**
Generate a complete Odoo-backed PWA project from scratch.

**Usage**:
```
"Create an offline-first PWA for inventory management with Odoo backend"
"Generate a new Odoo PWA for expense tracking using SvelteKit"
```

### 2. **add-odoo-model**
Add integration for additional Odoo models to existing projects.

**Usage**:
```
"Add a new model for tasks to my Odoo PWA"
"Integrate product catalog model"
```

### 3. **create-cache-store**
Generate cache stores for offline data management.

**Usage**:
```
"Create a cache store for categories"
```

## 🛠️ Quick Start

### Generate a New Project

Talk to Claude naturally:

```
"I want to create an offline PWA for tracking expenses with Odoo Studio backend.
Use SvelteKit and deploy to Vercel."
```

Claude will invoke the `create-odoo-pwa` skill and ask for:
- Project name (e.g., "expense-tracker")
- Primary Odoo model name (e.g., "expense")
- Model display name (e.g., "Expense")
- Deployment target (e.g., "vercel")

### Add a Model to Existing Project

```
"Add a category model to track expense categories"
```

Claude will invoke `add-odoo-model` and generate:
- Cache store for categories
- Form and list pages
- API integration
- Navigation updates

## 📁 Generated Project Structure

```
my-odoo-pwa/
├── src/
│   ├── lib/
│   │   ├── odoo.js              # Odoo API client
│   │   ├── db.js                # IndexedDB manager
│   │   ├── utils.js             # Utilities
│   │   └── stores/
│   │       └── cache.js         # Smart cache store
│   ├── routes/
│   │   ├── +layout.svelte       # Root layout
│   │   ├── +layout.js           # SSR/CSR config
│   │   ├── +page.svelte         # Add form
│   │   ├── list/+page.svelte    # List view
│   │   └── api/odoo/+server.js  # Server proxy
│   └── app.html                 # HTML template
├── static/
│   ├── manifest.json            # PWA manifest
│   ├── icon-192.png             # App icon
│   └── icon-512.png             # App icon
├── .env.example                 # Environment template
├── svelte.config.js             # SvelteKit config
├── vite.config.js               # Vite + PWA config
├── package.json                 # Dependencies
├── README.md                    # User guide
└── CLAUDE.md                    # Architecture docs
```

## 🏗️ Architecture

### Three-Layer Data Flow

```
Frontend Component (Svelte/React/Vue)
    ↓
Cache Store (Framework Store)
    ↓
API Client (Frontend)
    ↓
Server Route (/api/odoo)
    ↓
Odoo JSON-RPC Backend
```

### Key Patterns

1. **Smart Caching**: Load from cache instantly, sync in background if stale
2. **Incremental Sync**: Only fetch records with `id > lastRecordId`
3. **Optimistic Updates**: Update UI immediately, sync to server in background
4. **Offline Queue**: Save changes locally when offline, sync when online

## 🔧 Odoo Setup Requirements

### Create Odoo Studio Model

1. Log into Odoo instance
2. Navigate to Studio
3. Create new model with `x_` prefix (e.g., `x_expense`)
4. Add fields with `x_studio_` prefix

### Get API Credentials

1. Settings → Users & Companies → Users
2. Select your user
3. Generate API Key
4. Use in `.env` file

## 📝 Example Usage

### Expense Tracking App

```
User: "Create a PWA for splitting expenses with roommates using Odoo"

Claude:
1. Asks for:
   - Project name: "expense-split"
   - Model name: "expense"
   - Display name: "Expense"
   - Deployment: "vercel"

2. Generates complete project with:
   - Expense form with offline support
   - List view with search/filter
   - Smart caching for instant load
   - PWA for mobile install
   - Vercel deployment config
```

### Inventory Management

```
User: "Generate an inventory tracker with Odoo backend"

Claude: Creates "inventory-tracker" with:
- Item management forms
- Stock level tracking
- Offline data entry
- Auto-sync when online
```

## 🌐 Deployment

Generated projects include deployment configs for:

- **Vercel**: `vercel.json` + auto-deploy
- **GitHub Pages**: GitHub Actions workflow
- **Cloudflare Pages**: `wrangler.toml`
- **Netlify**: `netlify.toml`

Set environment variables in your deployment platform:
- `ODOO_URL`
- `ODOO_DB`
- `ODOO_USERNAME`
- `ODOO_API_KEY`
- `ODOO_PRIMARY_MODEL`

## 📚 Documentation

Each generated project includes:

- **README.md**: Setup and deployment guide
- **CLAUDE.md**: Architecture documentation for Claude Code
- **Inline comments**: Detailed code documentation

## 🤝 Contributing

Contributions welcome! This plugin is designed to be extended with:

- More framework templates (React, Vue)
- Additional deployment targets
- UI component libraries
- Advanced sync strategies

## 📄 License

MIT

## 🔗 Links

- [Odoo Documentation](https://www.odoo.com/documentation/)
- [SvelteKit Documentation](https://kit.svelte.dev/)
- [Claude Code Documentation](https://docs.claude.com/claude-code)

## ⚡ Roadmap

- [ ] React and Vue template support
- [ ] Visual form builder
- [ ] Advanced conflict resolution
- [ ] Real-time sync with Odoo webhooks
- [ ] Multi-language (i18n) support
- [ ] Mobile app generation (React Native/Capacitor)
- [ ] Batch operations
- [ ] Data export/import utilities

---

**Built with ❤️ for the Odoo and PWA communities**

Generated projects follow the proven patterns from [expense-split-pwa](https://github.com/jamshid/expense-split-pwa)
