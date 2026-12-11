# 🌱 Harvesta: Fresh From Farm

**Harvesta** is a Python-based agricultural e-commerce web application prototype designed to connect farmers directly with customers.

- **Live demo:** https://vidhurkarthegeyan777-harvesta---freshfromfarm-app-4shmga.streamlit.app/
- **GitHub repository:** https://github.com/Vidhurkarthegeyan777/Harvesta---FreshFromFarm

## 1. What is the project?

Harvesta: Fresh From Farm is a digital marketplace prototype for agricultural products. It is designed to provide separate experiences for **customers**, **farmers**, and **administrators**. Customers can explore products and use shopping-related interfaces; farmers have dedicated product and order management pages; and administrators have marketplace management interfaces.

The long-term goal is to support a convenient, transparent farm-to-customer purchasing experience.

## 2. Why did we create it?

We created Harvesta to address challenges in traditional agricultural selling and buying:

- Farmers may have limited access to customers beyond their local markets.
- Multiple intermediaries can make pricing less transparent.
- Customers need convenient ways to discover locally available farm products.
- Small farmers can benefit from a simple digital channel to showcase their produce.

Our aim is to give farmers more opportunities to reach customers and make agricultural shopping easier for consumers.

## 3. Which technologies and tools did we use?

| Technology / Tool | Use in the project |
| --- | --- |
| **Python** | Main programming language and application logic |
| **Streamlit** | Interactive web interface and navigation |
| **Git** | Version control and feature branches |
| **GitHub** | Source code hosting and team collaboration |
| **Streamlit Community Cloud** | Hosting the public prototype |
| **GitHub Codespaces** | Cloud-based development environment used during development |
| **Python virtual environment (`.venv`)** | Isolating project dependencies |
| **pip / `requirements.txt`** | Installing and documenting dependencies |
| **Python compilation tools** | Checking code for syntax errors |
| **Supabase / PostgreSQL** | Database integration being explored; do not assume this is fully deployed |

**AI/ML note:** Product recommendations, price prediction, and demand forecasting are possible future enhancements. Specific trained models and libraries have not yet been verified in the deployed project.

## 4. What are the project features?

### Customer-facing interfaces
- Home page and marketplace/shop view
- Agricultural product browsing
- Shopping cart interface
- Order-related pages in the project structure

### Farmer-facing interfaces
- Farmer dashboard
- Product management page
- Farmer order management page

### Administrator-facing interfaces
- User management page
- Marketplace management page
- Order management and overview pages

### Development and deployment
- Modular Python project structure
- GitHub repository with version history
- Public Streamlit deployment

> **Project status:** Harvesta is a prototype under development. The presence of a page or module does not guarantee every workflow is fully operational. Payment processing, production security, database persistence, and AI/ML features should be verified or completed before real customer use.

## 5. How can someone run this project?

### Prerequisites

- Git
- Python **3.10 or newer** recommended for modern Python syntax (check the repository's actual requirements and runtime configuration)
- An internet connection to clone the repository and install packages

### Step 1: Clone the repository

```bash
git clone https://github.com/Vidhurkarthegeyan777/Harvesta---FreshFromFarm.git
cd Harvesta---FreshFromFarm
```

### Step 2: Create a virtual environment

On **macOS / Linux**:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On **Windows (PowerShell)**:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 4: Run the application

```bash
python -m streamlit run app.py
```

Open the local URL displayed in your terminal, typically **http://localhost:8501**.

### Step 5: Optional syntax check

```bash
python -m compileall -q app.py ffm views
```

### Troubleshooting

- **`No module named streamlit`**: Activate `.venv` and reinstall dependencies from `requirements.txt`.
- **Import or syntax errors**: Make sure you cloned the latest project version and are using a compatible Python version.
- **Database or credentials error**: Some functionality may require environment variables or Streamlit secrets. Obtain configuration details from the project maintainers. Never commit passwords or API keys.
- **A page does not work**: Some features are still under development; use the deployed demo to see the currently available experience.

## 6. Project team

| Member | Responsibility |
| --- | --- |
| Akhila Fathima | Frontend development |
| Paul Raj | Backend development |
| Thirupura Devi | Database management |
| Kabinesh | AI/ML development and research |
| Vidhur Karthegeyan | Software testing, GitHub management, and project presentation |

## 7. Future improvements

- Complete and validate persistent database integration
- Strengthen authentication, authorization, and security
- Integrate secure payment processing
- Add delivery and order tracking
- Explore AI-driven recommendations and demand forecasting
- Conduct real-world pilot testing with farmers and customers
- Expand automated testing

---

**Harvesta: Connecting farmers and customers through technology.**
