import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, assetQrUrl } from "./api.js";

const emptyAsset = {
  asset_name: "",
  department_id: "",
  category_id: "",
  subcategory_id: "",
  supplier: "",
  supplier_contact: "",
  purchase_price: "",
  purchase_date: "",
  building: "",
  room: "",
  responsible_person: "",
  responsible_person_contact: "",
  condition_status: "Working",
  description: "",
};

function formValuesForAsset(asset) {
  const textFields = [
    "supplier",
    "supplier_contact",
    "building",
    "room",
    "responsible_person",
    "responsible_person_contact",
    "description",
  ];
  return {
    ...emptyAsset,
    ...asset,
    department_id: asset.department_id ?? "",
    category_id: asset.category_id ?? "",
    subcategory_id: asset.subcategory_id ?? "",
    condition_status: asset.condition_status || "Working",
    ...Object.fromEntries(textFields.map((field) => [field, asset[field] ?? ""])),
    purchase_price: asset.purchase_price ?? "",
    purchase_date: asset.purchase_date?.slice(0, 10) ?? "",
  };
}

function CategoryCounts({ counts = [] }) {
  return <section className="card category-count-card">
    <h2>Assets by category</h2>
    {counts.length ? <div className="category-counts">{counts.map(({ category, count }) =>
      <div className="category-count-item" key={category}><span>{category}</span><strong>{count}</strong></div>
    )}</div> : <p className="muted">No categorized assets yet.</p>}
  </section>;
}

function Header({ admin = false }) {
  return (
    <header className="topbar">
      <Link to="/" className="brand">
        <img src="/images/collegelogo.png" alt="" />
        <span><strong>Pimpri Chinchwad University</strong><small>Learn | Grow | Achieve</small></span>
      </Link>
      <nav>
        <Link to="/assets">Assets</Link>
        {admin ? <><Link to="/admin">Admin dashboard</Link><Link to="/admin/categories">Categories</Link></> : <Link to="/admin/login">Admin portal</Link>}
      </nav>
    </header>
  );
}

function Page({ children, admin }) {
  return <><Header admin={admin} /><main className="page">{children}</main><footer>© 2026 Pimpri Chinchwad University · Smart College Asset Management System</footer></>;
}

function useLoad(loader, deps = []) {
  const [state, setState] = useState({ loading: true, error: "", data: null });
  useEffect(() => {
    let active = true;
    setState((current) => ({ loading: true, error: "", data: current.data }));
    loader().then((data) => active && setState({ loading: false, error: "", data }))
      .catch((error) => active && setState({ loading: false, error: error.message, data: null }));
    return () => { active = false; };
  // Loader identity is intentionally controlled by the caller's dependency list.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return state;
}

function Assets() {
  const [category, setCategory] = useState("");
  const [subcategory, setSubcategory] = useState("");
  const { loading, error, data: assets } = useLoad(() => api.assets(), []);
  const [search, setSearch] = useState("");
  const categoryOptions = [...new Set((assets || []).map((asset) => asset.category).filter(Boolean))];
  const subcategoryOptions = category
    ? [...new Set((assets || []).filter((asset) => asset.category === category).map((asset) => asset.subcategory).filter(Boolean))]
    : [];
  const normalizedSearch = search.trim().toLowerCase();
  const visible = (assets || []).filter((asset) =>
    (!category || asset.category === category)
    && (!subcategory || asset.subcategory === subcategory)
    && [asset.asset_name, asset.asset_code, asset.category, asset.subcategory]
      .some((value) => String(value ?? "").toLowerCase().includes(normalizedSearch)),
  );
  return <Page><div className="page-heading"><div><p className="eyebrow">ASSET REGISTER</p><h1>Registered college assets</h1><p>Browse and search university equipment.</p></div><Link className="button" to="/admin/login">+ Add new asset</Link></div>
    <section className="card"><div className="toolbar"><div><span className="muted">Matching assets</span><strong className="count">{loading ? "…" : visible.length}</strong></div><div className="asset-filters">
      <label>Main category<select value={category} onChange={(event) => { setCategory(event.target.value); setSubcategory(""); }}><option value="">All categories</option>{categoryOptions.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
      <label>Subcategory<select value={subcategory} onChange={(event) => setSubcategory(event.target.value)} disabled={!category}><option value="">All subcategories</option>{subcategoryOptions.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
      <label className="search-label">Search<input className="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, code, category…" aria-label="Search assets by name, code, category, or subcategory" /></label>
    </div></div>
      {loading ? <p className="muted">Loading assets…</p> : error ? <p className="error">{error}</p> : visible.length === 0 ? <div className="empty"><h2>{assets.length ? "No matching assets" : "No assets found"}</h2><p>{assets.length ? "Try another search." : "No assets have been registered yet."}</p></div> :
        <div className="table-wrap"><table><thead><tr><th>Asset name</th><th>Asset code</th><th>Main category</th><th>Subcategory</th><th>Department</th><th>Room</th><th>Condition</th><th /></tr></thead><tbody>{visible.map((asset) => <tr key={asset.id}><td><strong>{asset.asset_name}</strong></td><td className="code">{asset.asset_code}</td><td>{asset.category || "Not specified"}</td><td>{asset.subcategory || "Not specified"}</td><td>{asset.department || "Not specified"}</td><td>{asset.room || "Not specified"}</td><td>{asset.condition_status || "Not specified"}</td><td><Link className="small-button" to={`/assets/${asset.id}`}>Details</Link></td></tr>)}</tbody></table></div>}
    </section>
  </Page>;
}

function AssetDetails() {
  const { id } = useParams();
  const { loading, error, data: asset } = useLoad(() => api.asset(id), [id]);
  if (loading) return <Page><p className="muted">Loading asset…</p></Page>;
  if (error) return <Page><div className="card"><h1>Unable to load asset</h1><p className="error">{error}</p><Link className="button secondary" to="/assets">Back to assets</Link></div></Page>;
  const fields = [["Category", asset.category], ["Subcategory", asset.subcategory], ["Building", asset.building], ["Department", asset.department], ["Room number", asset.room], ["Condition", asset.condition_status]];
  return <Page><div className="page-heading"><div><p className="eyebrow">ASSET DETAILS</p><h1>{asset.asset_name}</h1><p>Asset ID: <span className="code">{asset.asset_code || asset.id}</span></p></div></div>
    <section className="card"><h2>Asset information</h2><div className="details-grid">{fields.map(([label, value]) => <div className="detail" key={label}><span>{label}</span><strong>{value || "Not provided"}</strong></div>)}</div>
      <div className="qr-card"><h2>Asset QR code</h2><img src={assetQrUrl(asset.id)} alt={`QR code for ${asset.asset_name}`} /><p>Scan this code to open the asset details.</p></div>
      <div className="form-actions"><Link className="button secondary" to="/assets">← Back to assets</Link></div></section>
  </Page>;
}

function Login({ onLogin }) {
  const [adminId, setAdminId] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.login(adminId, password);
      await onLogin();
      const returnPath = location.state?.from?.pathname;
      navigate(returnPath?.startsWith("/admin") ? returnPath : "/admin", {
        replace: true,
      });
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return <main className="auth-page">
    <div className="auth-shell">
      <section className="auth-brand-panel">
        <img src="/images/collegelogo.png" alt="Pimpri Chinchwad University logo" />
        <p className="auth-kicker">PCU · ADMINISTRATION</p>
        <h1>Pimpri Chinchwad University</h1>
        <p className="auth-system-name">Smart Asset Management System</p>
        <p className="auth-brand-copy">Secure access to the university asset register and management tools.</p>
      </section>
      <section className="auth-card">
        <p className="eyebrow">AUTHORIZED ACCESS</p>
        <h2>Administrator sign in</h2>
        <p className="muted">Use your administrator credentials to continue.</p>
        {error && <p className="error notice" role="alert">{error}</p>}
        <form onSubmit={submit}>
          <label htmlFor="admin-id">Admin ID</label>
          <input
            id="admin-id"
            autoComplete="username"
            required
            value={adminId}
            onChange={(event) => setAdminId(event.target.value)}
          />
          <label htmlFor="admin-password">Password</label>
          <div className="auth-password-field">
            <input
              id="admin-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <button
              type="button"
              className="password-visibility"
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
              onClick={() => setShowPassword((visible) => !visible)}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
          <button className="button auth-submit" disabled={busy}>
            {busy ? "Signing in…" : "Sign in securely"}
          </button>
        </form>
        <p className="auth-footnote">Public asset details remain available through their QR codes.</p>
      </section>
    </div>
    <footer className="auth-footer">© 2026 Pimpri Chinchwad University</footer>
  </main>;
}

function RequireAdmin({ isAdmin, children }) {
  const location = useLocation();
  return isAdmin
    ? children
    : <Navigate to="/" replace state={{ from: location }} />;
}

function Admin({ onLogout }) {
  const [filters, setFilters] = useState({
    department_id: "",
    category_id: "",
    search: "",
    building: "",
    room: "",
    condition_status: "",
    include_inactive: false,
    page: 1,
    page_size: 20,
  });
  const [refreshKey, setRefreshKey] = useState(0);
  const { loading: departmentsLoading, data: departments = [] } = useLoad(
    () => api.departments(),
    [],
  );
  const { loading: categoriesLoading, data: categories = [] } = useLoad(
    () => filters.department_id
      ? api.categories({ departmentId: filters.department_id })
      : Promise.resolve([]),
    [filters.department_id],
  );
  const dependencies = [
    filters.department_id, filters.category_id, filters.search, filters.building,
    filters.room, filters.condition_status, filters.include_inactive,
    filters.page, refreshKey,
  ];
  const { loading, error, data } = useLoad(
    async () => Promise.all([api.dashboard(), api.adminAssets(filters)]),
    dependencies,
  );
  const [actionError, setActionError] = useState("");
  const navigate = useNavigate();
  function updateFilter(name, value) {
    setFilters((current) => ({
      ...current,
      [name]: value,
      ...(name === "department_id" ? { category_id: "" } : {}),
      page: 1,
    }));
  }
  async function logout() {
    setActionError("");
    try {
      await api.logout();
      await onLogout();
      navigate("/", { replace: true });
    } catch (failure) {
      setActionError(failure.message);
    }
  }
  async function removeAsset(asset) {
    if (!window.confirm(`Deactivate ${asset.asset_name}? It will be hidden from the public asset register.`)) return;
    setActionError("");
    try { await api.deleteAsset(asset.id); setRefreshKey((key) => key + 1); }
    catch (failure) { setActionError(failure.message); }
  }
  return <Page admin><div className="page-heading"><div><p className="eyebrow">ADMIN PORTAL</p><h1>Welcome, administrator</h1><p>Manage university assets from your dashboard.</p></div><button className="button danger" onClick={logout}>Logout</button></div>
    {loading ? <p className="muted">Loading dashboard…</p> : error ? <p className="error">{error}</p> : <>
      <section className="card stat admin-stat"><span>Total registered assets</span><strong>{data[0].total_assets}</strong></section>
      <CategoryCounts counts={data[0].category_counts} />
      <div className="toolbar admin-toolbar"><h2>Asset management</h2><div className="row-actions"><Link className="button secondary" to="/admin/categories">Manage categories</Link><Link className="button" to="/admin/assets/new">+ Add new asset</Link></div></div>
      {actionError && <p className="error notice" role="alert">{actionError}</p>}
      <section className="card inventory-card">
        <div className="inventory-filters">
          <label>Department<select value={filters.department_id} onChange={(event) => updateFilter("department_id", event.target.value)}><option value="">All departments</option>{departments.map((item) => <option key={item.id} value={item.id}>{item.department_name}</option>)}</select></label>
          <label>Category<select value={filters.category_id} onChange={(event) => updateFilter("category_id", event.target.value)} disabled={!filters.department_id || categoriesLoading}><option value="">All categories</option>{categories.map((item) => <option key={item.id} value={item.id}>{item.category_name}</option>)}</select></label>
          <label>Condition<select value={filters.condition_status} onChange={(event) => updateFilter("condition_status", event.target.value)}><option value="">All conditions</option>{["Working", "Under Maintenance", "Damaged", "Missing", "Retired"].map((item) => <option key={item}>{item}</option>)}</select></label>
          <label>Building<input value={filters.building} onChange={(event) => updateFilter("building", event.target.value)} /></label>
          <label>Room<input value={filters.room} onChange={(event) => updateFilter("room", event.target.value)} /></label>
          <label className="search-label">Search<input value={filters.search} onChange={(event) => updateFilter("search", event.target.value)} placeholder="Name, code, location, responsible person…" /></label>
          <label className="checkbox-label"><input type="checkbox" checked={filters.include_inactive} onChange={(event) => updateFilter("include_inactive", event.target.checked)} /> Include inactive assets</label>
        </div>
        {departmentsLoading && <p className="muted">Loading department filters…</p>}
        <p className="muted inventory-count">{data[1].total} matching assets</p>
        {data[1].items.length === 0 ? <p className="empty">No assets match these filters.</p> : <div className="table-wrap"><table><thead><tr><th>Asset name</th><th>Asset code</th><th>Department / category</th><th>Location</th><th>Condition</th><th>Actions</th></tr></thead><tbody>{data[1].items.map((asset) => <tr key={asset.id}><td><strong>{asset.asset_name}</strong>{!asset.is_active && <span className="status-badge inactive">Inactive</span>}</td><td className="code">{asset.asset_code}</td><td>{asset.department || "Not specified"}<small className="table-secondary">{asset.category || "Uncategorized"} / {asset.subcategory || "No subcategory"}</small></td><td>{asset.building || "—"}<small className="table-secondary">{asset.room || "No room"}</small></td><td><span className={`status-badge ${asset.condition_status?.toLowerCase().replaceAll(" ", "-") || ""}`}>{asset.condition_status || "Unknown"}</span></td><td className="row-actions"><Link className="small-button" to={`/assets/${asset.id}`}>View</Link><Link className="small-button pale" to={`/admin/assets/${asset.id}/edit`}>Edit</Link>{asset.is_active && <button className="small-button delete" onClick={() => removeAsset(asset)}>Deactivate</button>}</td></tr>)}</tbody></table></div>}
        <div className="pagination"><button className="button secondary" disabled={data[1].page <= 1} onClick={() => setFilters((current) => ({ ...current, page: current.page - 1 }))}>Previous</button><span>Page {data[1].page} of {data[1].total_pages}</span><button className="button secondary" disabled={data[1].page >= data[1].total_pages} onClick={() => setFilters((current) => ({ ...current, page: current.page + 1 }))}>Next</button></div>
      </section>
    </>}</Page>;
}

function CategoryManager() {
    const { loading: departmentsLoading, error: departmentsError, data: departments = [] } = useLoad(
      () => api.departments(),
      [],
    );
    const [departmentId, setDepartmentId] = useState("");
    const [categoryName, setCategoryName] = useState("");
    const [subcategoryNames, setSubcategoryNames] = useState({});
    const [refreshKey, setRefreshKey] = useState(0);
    const [actionError, setActionError] = useState("");
    useEffect(() => {
      if (!departmentId && departments.length) setDepartmentId(String(departments[0].id));
    }, [departmentId, departments]);
    const { loading, error, data: allCategories = [] } = useLoad(
      () => api.categories({ includeInactive: true }),
      [refreshKey],
    );
    const categories = allCategories.filter(
      (category) => category.department_id === Number(departmentId) || category.department_id === null,
    );
    async function perform(action) {
      setActionError("");
      try {
        await action();
        setRefreshKey((key) => key + 1);
      } catch (failure) {
        setActionError(failure.message);
      }
    }
    async function addCategory(event) {
      event.preventDefault();
      await perform(async () => {
        await api.createCategory({ department_id: Number(departmentId), category_name: categoryName });
        setCategoryName("");
      });
    }
    async function editCategory(category) {
      const category_name = window.prompt("Category name", category.category_name);
      if (category_name === null) return;
      await perform(() => api.updateCategory(category.id, {
        department_id: category.department_id,
        category_name,
        is_active: category.is_active,
      }));
    }
    async function assignCategory(category) {
      await perform(() => api.updateCategory(category.id, {
        department_id: Number(departmentId),
        category_name: category.category_name,
        is_active: category.is_active,
      }));
    }
    async function toggleCategory(category) {
      const action = category.is_active ? "deactivate" : "reactivate";
      if (!window.confirm(`${action[0].toUpperCase()}${action.slice(1)} ${category.category_name}?`)) return;
      await perform(() => api.updateCategory(category.id, {
        department_id: category.department_id,
        category_name: category.category_name,
        is_active: !category.is_active,
      }));
    }
    async function addSubcategory(event, category) {
      event.preventDefault();
      const name = subcategoryNames[category.id]?.trim();
      if (!name) return;
      await perform(async () => {
        await api.createSubcategory({ category_id: category.id, subcategory_name: name });
        setSubcategoryNames((current) => ({ ...current, [category.id]: "" }));
      });
    }
    async function editSubcategory(subcategory) {
      const subcategory_name = window.prompt("Subcategory name", subcategory.subcategory_name);
      if (subcategory_name === null) return;
      await perform(() => api.updateSubcategory(subcategory.id, {
        subcategory_name,
        is_active: subcategory.is_active,
      }));
    }
    async function toggleSubcategory(subcategory) {
      const action = subcategory.is_active ? "deactivate" : "reactivate";
      if (!window.confirm(`${action[0].toUpperCase()}${action.slice(1)} ${subcategory.subcategory_name}?`)) return;
      await perform(() => api.updateSubcategory(subcategory.id, {
        subcategory_name: subcategory.subcategory_name,
        is_active: !subcategory.is_active,
      }));
    }
    return <Page admin>
      <div className="page-heading"><div><p className="eyebrow">ADMIN PORTAL</p><h1>Category management</h1><p>Configure department categories and their subcategories.</p></div><Link className="button secondary" to="/admin">Back to dashboard</Link></div>
      {(actionError || departmentsError || error) && <p className="error notice" role="alert">{actionError || departmentsError || error}</p>}
      <section className="card taxonomy-panel">
        <label>Department<select value={departmentId} onChange={(event) => setDepartmentId(event.target.value)} disabled={departmentsLoading}><option value="">Select department</option>{departments.map((item) => <option key={item.id} value={item.id}>{item.department_name} ({item.department_code})</option>)}</select></label>
        <form className="taxonomy-add" onSubmit={addCategory}><label>New category<input value={categoryName} onChange={(event) => setCategoryName(event.target.value)} required maxLength={120} /></label><button className="button" disabled={!departmentId}>Add category</button></form>
        <p className="muted">Legacy categories without a department appear here so they can be assigned without changing existing asset records.</p>
      </section>
      {loading ? <p className="muted">Loading categories…</p> : categories.length === 0 ? <section className="card empty"><h2>No categories configured</h2><p>Add categories for this department using the form above.</p></section> : <div className="taxonomy-list">
        {categories.map((category) => <section className={`card taxonomy-category ${category.is_active ? "" : "is-inactive"}`} key={category.id}>
          <div className="taxonomy-heading"><div><h2>{category.category_name} {!category.is_active && <span className="status-badge inactive">Inactive</span>}</h2><p className="muted">{category.department_name || "No department"} · {category.asset_count} assets</p></div><div className="row-actions">
            {category.department_id === null && <button className="small-button" disabled={!departmentId} onClick={() => assignCategory(category)}>Assign to {departments.find((item) => item.id === Number(departmentId))?.department_name}</button>}
            <button className="small-button pale" onClick={() => editCategory(category)}>Rename</button>
            <button className="small-button delete" onClick={() => toggleCategory(category)}>{category.is_active ? "Deactivate" : "Reactivate"}</button>
          </div></div>
          <div className="subcategory-list">{category.subcategories.map((subcategory) => <div className="subcategory-row" key={subcategory.id}>
            <span>{subcategory.subcategory_name}{!subcategory.is_active && <span className="status-badge inactive">Inactive</span>}<small className="table-secondary">{subcategory.asset_count} assets</small></span>
            <div className="row-actions"><button className="small-button pale" onClick={() => editSubcategory(subcategory)}>Rename</button><button className="small-button delete" onClick={() => toggleSubcategory(subcategory)}>{subcategory.is_active ? "Deactivate" : "Reactivate"}</button></div>
          </div>)}</div>
          {category.is_active && category.department_id !== null && <form className="taxonomy-add subcategory-add" onSubmit={(event) => addSubcategory(event, category)}><label>Add subcategory<input value={subcategoryNames[category.id] || ""} onChange={(event) => setSubcategoryNames((current) => ({ ...current, [category.id]: event.target.value }))} maxLength={120} required /></label><button className="button secondary">Add subcategory</button></form>}
        </section>)}
      </div>}
    </Page>;
}

const formSections = [
  { title: "Asset details", fields: [["asset_name", "Asset name", "text", true], ["condition_status", "Condition", "select", true], ["description", "Description", "textarea"]] },
  { title: "Supplier information", fields: [["supplier", "Supplier name", "text"], ["supplier_contact", "Supplier contact", "tel"]] },
  { title: "Purchase information", fields: [["purchase_price", "Purchase price (₹)", "number"], ["purchase_date", "Purchase date", "date"]] },
  { title: "Asset location and responsibility", fields: [["building", "Building", "text"], ["room", "Room number", "text"], ["responsible_person", "Responsible person", "text"], ["responsible_person_contact", "Responsible person contact", "tel"]] },
];

function AssetForm({ isAdmin, onRefresh }) {
  const { id } = useParams();
  const editing = Boolean(id);
  const { loading, error, data } = useLoad(() => editing ? api.adminAsset(id) : Promise.resolve(emptyAsset), [id]);
  const { loading: departmentsLoading, data: departments = [], error: departmentError } = useLoad(() => api.departments(), []);
  const [values, setValues] = useState(emptyAsset);
  const [saveError, setSaveError] = useState("");
  const [saving, setSaving] = useState(false);
  const navigate = useNavigate();
  useEffect(() => { if (data) setValues(formValuesForAsset(data)); }, [data]);
  const { loading: categoriesLoading, data: categories = [], error: categoryError } = useLoad(
    () => values.department_id
      ? api.categories({ departmentId: values.department_id })
      : Promise.resolve([]),
    [values.department_id],
  );
  const { loading: subcategoriesLoading, data: subcategories = [], error: subcategoryError } = useLoad(
    () => values.category_id
      ? api.subcategories(values.category_id)
      : Promise.resolve([]),
    [values.category_id],
  );
  if (!isAdmin) return <Page><p className="error">Administrator login required.</p><Link className="button" to="/admin/login">Sign in</Link></Page>;
  if (loading) return <Page><p className="muted">Loading form…</p></Page>;
  if (error) return <Page><p className="error">{error}</p></Page>;
  function change(event) {
    const { name, value } = event.target;
    setValues((current) => {
      if (name === "department_id") return { ...current, department_id: value, category_id: "", subcategory_id: "" };
      if (name === "category_id") return { ...current, category_id: value, subcategory_id: "" };
      return { ...current, [name]: value };
    });
  }
  async function submit(event) {
    event.preventDefault(); setSaving(true); setSaveError("");
    const payload = { ...values, purchase_price: values.purchase_price === "" ? null : Number(values.purchase_price), purchase_date: values.purchase_date || null };
    try { const saved = editing ? await api.updateAsset(id, payload) : await api.createAsset(payload); await onRefresh(); navigate(`/assets/${saved.id}`); }
    catch (failure) { setSaveError(failure.message); }
    finally { setSaving(false); }
  }
  function renderField([name, label, type, required]) {
    if (name === "department_id") {
      return       <select name={name} value={values[name] ?? ""} onChange={change} required disabled={departmentsLoading}>
        <option value="">Select department</option>{departments.map((item) => <option key={item.id} value={item.id}>{item.department_name}</option>)}
      </select>;
    }
    if (name === "category_id") {
      return       <select name={name} value={values[name] ?? ""} onChange={change} required disabled={!values.department_id || categoriesLoading || !categories.length}>
        <option value="">Select category</option>{categories.map((item) => <option key={item.id} value={item.id}>{item.category_name}</option>)}
      </select>;
    }
    if (name === "subcategory_id") {
      return       <select name={name} value={values[name] ?? ""} onChange={change} required disabled={!values.category_id || subcategoriesLoading || !subcategories.length}>
        <option value="">Select subcategory</option>{subcategories.map((item) => <option key={item.id} value={item.id}>{item.subcategory_name}</option>)}
      </select>;
    }
    if (name === "condition_status") {
      return <select name={name} value={values[name] ?? "Working"} onChange={change} required>
        {["Working", "Under Maintenance", "Damaged", "Missing", "Retired"].map((item) => <option key={item}>{item}</option>)}
      </select>;
    }
    if (type === "textarea") return <textarea name={name} value={values[name] ?? ""} onChange={change} maxLength={4000} rows={4} />;
    return <input name={name} type={type} required={required} min={type === "number" ? "0" : undefined} step={type === "number" ? "0.01" : undefined} value={values[name] ?? ""} onChange={change} />;
  }
  const taxonomyError = departmentError || categoryError || subcategoryError;
  return <Page admin><div className="page-heading"><div><p className="eyebrow">ASSET REGISTER</p><h1>{editing ? "Edit asset" : "Register new asset"}</h1><p>{editing ? `Asset code: ${data.asset_code}` : "Add a university asset to the register."}</p></div></div>
    {(saveError || taxonomyError) && <p className="error notice" role="alert">{saveError || taxonomyError}</p>}
    <form className="card asset-form" onSubmit={submit}>
      <section className="form-section"><h2>Department classification</h2><div className="form-grid">
        {[["department_id", "Department"], ["category_id", "Category"], ["subcategory_id", "Subcategory"]].map(([name, label]) => <label key={name}>{label}{renderField([name, label, "select", true])}</label>)}
      </div></section>
      {formSections.map((section) => <section className="form-section" key={section.title}><h2>{section.title}</h2><div className="form-grid">{section.fields.map((field) => <label key={field[0]}>{field[1]}{renderField(field)}</label>)}</div></section>)}
      <div className="form-actions"><button className="button" disabled={saving}>{saving ? "Saving…" : editing ? "Update asset" : "Save asset"}</button><Link className="button secondary" to="/admin">Cancel</Link></div></form>
  </Page>;
}

export default function App() {
  const [isAdmin, setIsAdmin] = useState(false);
  const [authLoading, setAuthLoading] = useState(true);
  const navigate = useNavigate();

  async function refreshAuth() { const session = await api.session(); setIsAdmin(session.is_admin); }

  useEffect(() => { refreshAuth().catch(() => setIsAdmin(false)).finally(() => setAuthLoading(false)); }, []);

  useEffect(() => {
    function handleAuthExpired() {
      setIsAdmin(false);
      navigate("/", { replace: true });
    }
    window.addEventListener("auth:expired", handleAuthExpired);
    return () => window.removeEventListener("auth:expired", handleAuthExpired);
  }, [navigate]);

  if (authLoading) return <div className="loading-screen">Loading PCU Asset Portal…</div>;
  return <Routes>
    <Route path="/" element={isAdmin ? <Navigate to="/admin" replace /> : <Login onLogin={refreshAuth} />} />
    <Route path="/assets" element={<Assets />} />
    <Route path="/assets/:id" element={<AssetDetails />} />
    <Route path="/admin/login" element={<Navigate to="/" replace />} />
    <Route path="/admin" element={<RequireAdmin isAdmin={isAdmin}><Admin onLogout={refreshAuth} /></RequireAdmin>} />
    <Route path="/admin/categories" element={<RequireAdmin isAdmin={isAdmin}><CategoryManager /></RequireAdmin>} />
    <Route path="/admin/assets/new" element={<RequireAdmin isAdmin={isAdmin}><AssetForm isAdmin={isAdmin} onRefresh={refreshAuth} /></RequireAdmin>} />
    <Route path="/admin/assets/:id/edit" element={<RequireAdmin isAdmin={isAdmin}><AssetForm isAdmin={isAdmin} onRefresh={refreshAuth} /></RequireAdmin>} />
    <Route path="/admin/*" element={<RequireAdmin isAdmin={isAdmin}><Page><div className="card"><h1>Page not found</h1><Link to="/admin">Return to dashboard</Link></div></Page></RequireAdmin>} />
    <Route path="*" element={<Page><div className="card"><h1>Page not found</h1><Link to="/">Return home</Link></div></Page>} />
  </Routes>;
}
