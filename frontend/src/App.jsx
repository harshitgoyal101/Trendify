import { useEffect, useMemo, useState } from "react";
import { Link, Route, Routes, useParams } from "react-router-dom";
import "./App.css";

const API_BASE_URL = "http://127.0.0.1:8000";

function resolveMediaUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  return `${API_BASE_URL}${url}`;
}

function HomePage({ cartItems }) {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const categoryMap = useMemo(() => {
    const map = {};
    categories.forEach((category) => {
      map[category.id] = category.name;
    });
    return map;
  }, [categories]);

  useEffect(() => {
    async function fetchData() {
      try {
        setLoading(true);
        setError("");

        const [productsRes, categoriesRes] = await Promise.all([
          fetch(`${API_BASE_URL}/api/products/`),
          fetch(`${API_BASE_URL}/api/categories/`),
        ]);

        if (!productsRes.ok || !categoriesRes.ok) {
          throw new Error("Failed to fetch products.");
        }

        const productsData = await productsRes.json();
        const categoriesData = await categoriesRes.json();

        setProducts(productsData.results || []);
        setCategories(categoriesData.results || []);
      } catch (err) {
        setError(err.message || "Something went wrong.");
      } finally {
        setLoading(false);
      }
    }

    fetchData();
  }, []);

  if (loading) {
    return <main className="container">Loading products...</main>;
  }

  if (error) {
    return <main className="container error">{error}</main>;
  }

  return (
    <main className="container">
      <header className="hero">
        <h1>Trendify</h1>
        <p>Discover our latest styles and best-selling products.</p>
        <p className="cart-summary">Cart items: {cartItems.length}</p>
      </header>

      <section className="product-grid">
        {products.map((product) => {
          const imageUrl = product.images?.[0]?.image || "";
          return (
            <article className="product-card" key={product.id}>
              <Link to={`/products/${product.id}`} className="product-link">
                {imageUrl ? (
                  <img
                    src={resolveMediaUrl(imageUrl)}
                    alt={product.name}
                    className="product-image"
                  />
                ) : (
                  <div className="product-image placeholder">No Image</div>
                )}
                <h2>{product.name}</h2>
                <p className="category">
                  {categoryMap[product.category] || "Uncategorized"}
                </p>
                <p className="description">{product.description}</p>
                <div className="product-meta">
                  <span className="price">${product.price}</span>
                  <span className="stock">{product.stock} in stock</span>
                </div>
              </Link>
            </article>
          );
        })}
      </section>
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

  function handleAddToCart(product) {
    setCartItems((prev) => [...prev, { id: product.id, name: product.name, price: product.price }]);
  }

  return (
    <Routes>
      <Route path="/" element={<HomePage cartItems={cartItems} />} />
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
  );
}

export default App;
