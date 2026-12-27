'use client'

import styles from "./about-us.module.css";
import Image from "next/image";

export default function AboutUsPage() {
  return (
    <div className={styles.pageWrapper}>
      <Image
        src="/images/deco1.png"
        alt=""
        aria-hidden="true"
        className={styles.deco1}
        width={120}
        height={120}
      />
      <Image
        src="/images/deco2.png"
        alt=""
        aria-hidden="true"
        className={styles.deco2}
        width={120}
        height={120}
      />
      <Image
        src="/images/deco3.png"
        alt=""
        aria-hidden="true"
        className={styles.deco3}
        width={120}
        height={120}
      />
      <Image
        src="/images/deco4.png"
        alt=""
        aria-hidden="true"
        className={styles.deco4}
        width={120}
        height={120}
      />
    <div className={styles.container}>
      <h1 className={styles.title}>About</h1>

      <section className={styles.section}>
        <h2>Project</h2>
        <p>
          An interactive web app, open to everyone, that compares the CO₂ emissions of different modes of transport.
          Enter a trip to get an estimate of its emissions for several modes and see the route on an interactive map.
          Car and train estimates use the official ADEME emission factors.
        </p>
      </section>

      <section className={styles.section}>
        <h2>How it started</h2>
        <p>EcoTrajet began as a university group project. I later rewrote the backend on my own.</p>
      </section>
    </div>
    </div>
  );
}
