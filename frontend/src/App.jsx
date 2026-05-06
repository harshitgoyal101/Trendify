import { useEffect, useState } from "react";
import { Link, Route, Routes, useParams } from "react-router-dom";
import "./App.css";

const API_BASE_URL = "http://127.0.0.1:8000";

function resolveMediaUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  const normalized = url.startsWith("/") ? url : `/${url}`;
  return `${API_BASE_URL}${normalized}`;
}

function getCategoryPath(category) {
  if (category?.slug) return `/categories/${category.slug}`;
  return "#";
}

function CategoryTreeNavbar({ categories }) {
  return (
    <header className="top-nav-shell">
      <div className="top-nav-inner">
        <Link to="/" className="brand-link">
          Trendify
        </Link>
        <nav className="top-nav">
          {categories.map((root) => (
            <div key={root.id} className="nav-root-item">
              <Link to={getCategoryPath(root)} className="nav-root-link">
                {root.name}
              </Link>
              {root.children?.length ? (
                <div className="mega-menu">
                  {root.children.map((group) => (
                    <div className="mega-col" key={group.id}>
                      <Link to={getCategoryPath(group)} className="mega-col-title">
                        {group.name}
                      </Link>
                      {group.children?.length ? (
                        <ul className="mega-sub-list">
                          {group.children.map((leaf) => (
                            <li key={leaf.id}>
                              <Link to={getCategoryPath(leaf)}>{leaf.name}</Link>
                            </li>
                          ))}
                        </ul>
                      ) : null}
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ))}
        </nav>
      </div>
    </header>
  );
}

function SubcategoryCard({ node }) {
  const imageUrl = node?.image_url || "";
  return (
    <Link to={getCategoryPath(node)} className="subcategory-card">
      {imageUrl ? (
        <img src={resolveMediaUrl(imageUrl)} alt={node.name} className="subcategory-image" />
      ) : (
        <div className="subcategory-image-placeholder">Image</div>
      )}
      <h3>{node.name}</h3>
      {node.children?.length ? (
        <p>{node.children.length} sub-categories</p>
      ) : (
        <p>Explore category</p>
      )}
    </Link>
  );
}

function CategorySection({ category }) {
  return (
    <section className="carousel-section">
      <div className="carousel-header">
        <h2>{category.name}</h2>
        <Link to={getCategoryPath(category)}>View all</Link>
      </div>
      <div className="subcategory-carousel" role="region" aria-label={category.name}>
        {(category.children || []).map((child) => (
          <SubcategoryCard key={child.id} node={child} />
        ))}
      </div>
    </section>
  );
}

function findCategoryBySlug(nodes, slug) {
  for (const node of nodes) {
    if (node.slug === slug) return node;
    const match = findCategoryBySlug(node.children || [], slug);
    if (match) return match;
  }
  return null;
}

function HomePage({ cartItems, categories, loading, error }) {

  if (loading) {
    return <main className="container">Loading categories...</main>;
  }

  if (error) {
    return <main className="container error">{error}</main>;
  }

  return (
    <main className="container">
      <header className="hero">
        <h1>Trendify</h1>
        <p>Browse all categories and sub-categories.</p>
        <p className="cart-summary">Cart items: {cartItems.length}</p>
      </header>

      {categories.map((category) => (
        <CategorySection key={category.id} category={category} />
      ))}
    </main>
  );
}

function CategoryDetailPage({ categories, loading, error }) {
  const { categorySlug } = useParams();

  if (loading) return <main className="container">Loading category...</main>;
  if (error) return <main className="container error">{error}</main>;

  const category = findCategoryBySlug(categories, categorySlug);
  if (!category) return <main className="container error">Category not found.</main>;

  return (
    <main className="container">
      <Link to="/" className="back-link">
        ← Back to home
      </Link>
      <header className="hero">
        <h1>{category.name}</h1>
        <p>Browse sub-categories.</p>
      </header>

      {category.children?.length ? (
        <CategorySection category={category} />
      ) : (
        <div className="empty-state">No sub-categories available.</div>
      )}
    </main>
  );
}

function ProductDetailPage({ onAddToCart, cartItems }) {
  const { productId } = useParams();
  const [product, setProduct] = useState(null);
  const [categoryName, setCategoryName] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchProduct() {
      try {
        setLoading(true);
        setError("");

        const productRes = await fetch(`${API_BASE_URL}/api/products/${productId}/`);
        if (!productRes.ok) {
          throw new Error("Product not found.");
        }
        const productData = await productRes.json();
        setProduct(productData);

        const categoriesRes = await fetch(`${API_BASE_URL}/api/categories/`);
        if (categoriesRes.ok) {
        const categoriesData = await categoriesRes.json();
        const match = (categoriesData.results || []).find(
            (category) => category.id === productData.category
          );
          setCategoryName(match?.name || "Uncategorized");
        }
      } catch (err) {
        setError(err.message || "Something went wrong.");
      } finally {
        setLoading(false);
      }
    }

    fetchProduct();
  }, [productId]);

  if (loading) return <main className="container">Loading product...</main>;
  if (error) return <main className="container error">{error}</main>;
  if (!product) return null;

  return (
    <main className="container">
      <Link to="/" className="back-link">
        ← Back to products
      </Link>

      <section className="detail-layout">
        <div className="detail-images">
          {product.images?.length ? (
            product.images.map((image) => (
              <img
                key={image.id}
                src={resolveMediaUrl(image.image)}
                alt={image.alt_text || product.name}
                className="detail-image"
              />
            ))
          ) : (
            <div className="detail-image placeholder">No Image</div>
          )}
        </div>

        <article className="detail-content">
          <h1>{product.name}</h1>
          <p className="category">{categoryName}</p>
          <p className="detail-price">${product.price}</p>
          <p className="description">{product.description}</p>
          <p className="stock">{product.stock} items in stock</p>
          <button
            className="add-to-cart-btn"
            type="button"
            onClick={() => onAddToCart(product)}
          >
            Add to cart
          </button>
          <p className="cart-summary">Cart items: {cartItems.length}</p>
        </article>
      </section>
    </main>
  );
}

function App() {
  const [cartItems, setCartItems] = useState(() => {
    const raw = localStorage.getItem("trendify_cart");
    if (!raw) return [];
    try {
      return JSON.parse(raw);
    } catch {
      return [];
    }
  });

  useEffect(() => {
    localStorage.setItem("trendify_cart", JSON.stringify(cartItems));
  }, [cartItems]);

  const [navCategories, setNavCategories] = useState([]);
  const [categoriesLoading, setCategoriesLoading] = useState(true);
  const [categoriesError, setCategoriesError] = useState("");

  useEffect(() => {
    async function fetchNavCategories() {
      try {
        setCategoriesLoading(true);
        setCategoriesError("");
        const res = await fetch(`${API_BASE_URL}/api/categories/tree/`);
        if (!res.ok) {
          throw new Error("Failed to fetch category tree");
        }
        const data = await res.json();
        setNavCategories(Array.isArray(data) ? data : data.results || []);
      } catch (err) {
        setCategoriesError(err.message || "Failed to load categories.");
        setNavCategories([]);
      } finally {
        setCategoriesLoading(false);
      }
    }

    fetchNavCategories();
  }, []);

  function handleAddToCart(product) {
    setCartItems((prev) => [...prev, { id: product.id, name: product.name, price: product.price }]);
  }

  return (
    <>
      <CategoryTreeNavbar categories={navCategories} />
      <Routes>
        <Route
          path="/"
          element={
            <HomePage
              cartItems={cartItems}
              categories={navCategories}
              loading={categoriesLoading}
              error={categoriesError}
            />
          }
        />
        <Route
          path="/categories/:categorySlug"
          element={
            <CategoryDetailPage
              categories={navCategories}
              loading={categoriesLoading}
              error={categoriesError}
            />
          }
        />
        <Route
          path="/products/:productId"
          element={
            <ProductDetailPage
              onAddToCart={handleAddToCart}
              cartItems={cartItems}
            />
          }
        />
        <Route path="*" element={<main className="container">Page not found.</main>} />
      </Routes>
    </>
  );
}

export default App;
