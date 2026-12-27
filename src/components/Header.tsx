"use client";

import { useEffect, useState } from "react";
import styles from "./style.module.css";
import Image from "next/image";
import Link from "next/link";

export default function Header() {
  const [dark, setDark] = useState(false);

  // The script in layout.tsx picks the theme before the first paint; the switch follows it.
  useEffect(() => setDark(document.documentElement.dataset.theme === "dark"), []);

  const toggleTheme = () => {
    const theme = dark ? "light" : "dark";
    setDark(!dark);
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  };

  return (
    <header className={styles.header}>
      <nav className={styles.nav}>
        <div className={styles.logo}>
          <Link href="/">
            <Image
              src="/images/logoHome.png"
              alt="EcoTrajet home"
              width={30}
              height={20}
              style={{ width: "auto", height: "auto" }}
            />
          </Link>
        </div>
        <ul className={styles.navLinks}>
          <li><Link href="/calculate">Try our calculations</Link></li>
          <li><Link href="/why-it-matters">Why It Matters</Link></li>
          <li><Link href="/about-us">About Us</Link></li>
        </ul>
        <div className={styles.actions}>
          <label className={styles.switch}>
            <input type="checkbox" role="switch" checked={dark} onChange={toggleTheme} aria-label="Dark mode" />
            <span className={styles.slider}></span>
          </label>
        </div>
      </nav>
    </header>
  );
}
