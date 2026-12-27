"use client";

import { useId, useRef, useState } from "react";
import { searchPlaces, type Suggestion } from "@/lib/geocode";
import styles from "./AddressField.module.css";

interface AddressFieldProps {
  label: string;
  onSelect: (place: Suggestion | null) => void; // null: the text no longer matches the picked place
}

export default function AddressField({ label, onSelect }: AddressFieldProps) {
  const id = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [text, setText] = useState("");
  const [results, setResults] = useState<Suggestion[]>([]);
  const [active, setActive] = useState(-1); // option highlighted with the arrow keys
  const [focused, setFocused] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const open = focused && results.length > 0;

  const showResults = (places: Suggestion[]) => {
    setResults(places);
    setActive(-1);
  };

  const search = async () => {
    if (text.trim().length < 2) return;
    inputRef.current?.focus(); // the arrow keys work on the list even after a click on the button
    showResults([]);
    setMessage("");
    setLoading(true);
    try {
      const places = await searchPlaces(text);
      // The text may have changed while waiting: these results would be for the old one.
      if (inputRef.current?.value !== text) return;
      showResults(places);
      if (places.length === 0) setMessage("No place found.");
    } catch (error) {
      console.error("Address search failed:", error);
      setMessage("The address search is unavailable, try again later.");
    } finally {
      setLoading(false);
    }
  };

  const pick = (place: Suggestion) => {
    setText(place.label);
    showResults([]);
    onSelect(place);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!open) return;
    if (e.key === "ArrowDown") setActive((active + 1) % results.length);
    else if (e.key === "ArrowUp") setActive(active <= 0 ? results.length - 1 : active - 1);
    else if (e.key === "Escape") showResults([]);
    else if (e.key === "Enter" && active >= 0) pick(results[active]);
    else return;
    e.preventDefault();
  };

  return (
    <form
      className={styles.field}
      onSubmit={(e) => {
        e.preventDefault();
        search();
      }}
    >
      <label htmlFor={id} className={styles.label}>{label}</label>
      <div className={styles.row}>
        <input
          id={id}
          ref={inputRef}
          type="text"
          className={styles.input}
          placeholder="City or address"
          autoComplete="off"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open}
          aria-controls={`${id}-list`}
          aria-activedescendant={open && active >= 0 ? `${id}-${active}` : undefined}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            showResults([]);
            setMessage("");
            onSelect(null);
          }}
          onKeyDown={handleKeyDown}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
        />
        <button
          className={styles.searchButton}
          type="submit"
          disabled={loading}
          aria-label={`Search the ${label.toLowerCase()}`}
        >
          {loading ? "..." : "🔍"}
        </button>
        <ul id={`${id}-list`} role="listbox" aria-label={`${label} suggestions`} className={styles.suggestions} hidden={!open}>
          {results.map((result, index) => (
            <li
              key={result.label}
              id={`${id}-${index}`}
              role="option"
              aria-selected={index === active}
              className={styles.suggestion}
              ref={index === active ? (item) => item?.scrollIntoView({ block: "nearest" }) : undefined}
              onMouseDown={(e) => {
                e.preventDefault(); // keep the focus in the field
                pick(result);
              }}
            >
              {result.label}
            </li>
          ))}
        </ul>
      </div>
      <p role="status" className={styles.message}>{message}</p>
    </form>
  );
}
