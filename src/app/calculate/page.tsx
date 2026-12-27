"use client";

import { useState, useEffect } from "react";
import dynamic from "next/dynamic";
import styles from "./calculate.module.css";
import { calculateMultimodalRoutes, RouteRequestError, type RouteStep, type RouteSummary } from "@/lib/routeService";
import type { Suggestion } from "@/lib/geocode";
import AddressField from "@/components/AddressField";
import Image from "next/image";

// Display helpers
function capitalize(str: string) {
  if (!str) return '';
  return str.charAt(0).toUpperCase() + str.slice(1);
}
function getModeIcon(mode: string) {
  switch (mode) {
    case 'walk': return '🚶';
    case 'car': return '🚗';
    case 'bus': return '🚌';
    case 'train': return '🚆';
    case 'plane': return '✈️';
    case 'bike': return '🚲';
    case 'wait': return '⏳';
    default: return '➡️';
  }
}

// Leaflet needs the browser: load the map on the client only
const MapComponent = dynamic(() => import("@/components/MapComponent"), { ssr: false });

export default function CalculatePage() {
  const [loading, setLoading] = useState<boolean>(false);
  const [routeError, setRouteError] = useState<string | null>(null);
  const [backendMayBeDown, setBackendMayBeDown] = useState(false);
  const [selectedDeparture, setSelectedDeparture] = useState<Suggestion | null>(null);
  const [selectedDestination, setSelectedDestination] = useState<Suggestion | null>(null);
  const [routeSteps, setRouteSteps] = useState<RouteStep[]>([]);
  const [routeInfo, setRouteInfo] = useState<RouteSummary | null>(null);
  const [allRoutes, setAllRoutes] = useState<RouteSummary[]>([]);

  // Compute the routes once both places are picked
  useEffect(() => {
    let outdated = false; // a place changed while this trip was being computed
    const fetchRoute = async () => {
      setRouteInfo(null);
      setRouteSteps([]);
      setAllRoutes([]);
      setRouteError(null);
      setLoading(false);
      if (!selectedDeparture || !selectedDestination) return;
      try {
        setLoading(true);
        const departureCoords = {
          lat: selectedDeparture.y,
          lng: selectedDeparture.x
        };
        const destinationCoords = {
          lat: selectedDestination.y,
          lng: selectedDestination.x
        };
        const routes = await calculateMultimodalRoutes(departureCoords, destinationCoords);
        if (outdated) return;
        setAllRoutes(routes);
        setRouteInfo(routes[0]);
        setRouteSteps(routes[0]?.steps || []);
      } catch (error) {
        if (outdated) return;
        const refused = error instanceof RouteRequestError; // a normal answer, shown to the user
        if (!refused) console.error("Route calculation failed:", error);
        setBackendMayBeDown(!refused);
        setRouteError(
          error instanceof Error
            ? error.message
            : "The routing backend is unavailable.",
        );
      } finally {
        if (!outdated) setLoading(false);
      }
    };
    fetchRoute();
    return () => { outdated = true; };
  }, [selectedDeparture, selectedDestination]);

  // Formatting
  const formatDistance = (meters: number) => {
    return meters < 1000
      ? `${meters} m`
      : `${(meters / 1000).toFixed(1)} km`;
  };

  const formatDuration = (seconds: number) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);

    if (hours > 0) {
      return `${hours}h ${minutes}min`;
    } else {
      return `${minutes} min`;
    }
  };

  return (
    <div className={styles.container}>
      {/* Decorative images */}
      <Image
        src="/images/calculate/deco1.png"
        alt="Decoration 1"
        className={styles.deco1}
        width={500}
        height={300}
      />
      <Image
        src="/images/calculate/deco2.png"
        alt="Decoration 2"
        className={styles.deco2}
        width={500}
        height={300}
      />

      {/* Main content */}
      <h1 className={styles.title}>Calculate Your Carbon Footprint</h1>
      <p className={styles.subtitle}>Compare CO₂ emissions for your trip</p>

      <div className={styles.form}>
        <AddressField label="Departure" onSelect={setSelectedDeparture} />
        <AddressField label="Destination" onSelect={setSelectedDestination} />
      </div>

      {routeError && (
        <div className={styles.resultsContainer} role="alert">
          <h2 className={styles.resultsTitle}>Unable to calculate the route</h2>
          <p>{routeError}</p>
          {backendMayBeDown && <p>Please check that the local routing backend is running.</p>}
        </div>
      )}

      {routeInfo && (
        <div className={styles.resultsContainer}>
          <h2 className={styles.resultsTitle}>Route Information</h2>
          <p className={styles.routeMode} data-testid="mode-value">{routeInfo.label}</p>

          <div className={styles.resultsGrid}>
            <div className={styles.resultItem}>
              <span className={styles.resultLabel} data-testid="distance-label">Distance:</span>
              <span className={styles.resultValue} data-testid="distance-value">{formatDistance(routeInfo.distance)}</span>
            </div>

            <div className={styles.resultItem}>
              <span className={styles.resultLabel} data-testid="duration-label">Duration:</span>
              <span className={styles.resultValue} data-testid="duration-value">{formatDuration(routeInfo.duration)}</span>
            </div>

            <div className={styles.resultItem}>
              <span className={styles.resultLabel} data-testid="emissions-label">CO₂ Emissions:</span>
              <span className={styles.resultValue} data-testid="emissions-value">
                {routeInfo.co2Emissions} g
              </span>
            </div>
          </div>
          {routeInfo.railNote && (
            <p role="status" data-testid="rail-note">{routeInfo.railNote}</p>
          )}
        </div>
      )}

      {allRoutes.length > 1 && (
        <div className={styles.resultsContainer}>
          <h2 className={styles.resultsTitle}>Available itineraries</h2>
          <div className={styles.resultsGrid}>
            {allRoutes.map((route) => (
              <div
                key={route.label}
                className={styles.resultItem + (route === routeInfo ? ' ' + styles.selectedRoute : '')}
              >
                <span className={styles.resultLabel}>{route.label}</span>
                <span className={styles.resultValue}>{formatDistance(route.distance)}</span>
                <span className={styles.resultValue}>{formatDuration(route.duration)}</span>
                <span className={styles.resultValue}>{route.co2Emissions} g CO₂</span>
                {route === routeInfo ? (
                  <span className={styles.selectedBadge}>Selected</span>
                ) : (
                  <button
                    className={styles.selectButton}
                    aria-label={`Select ${route.label}`}
                    onClick={() => {
                      setRouteInfo(route);
                      setRouteSteps(route.steps || []);
                    }}
                  >
                    Select
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className={styles.mapContainer}>
        <MapComponent
          departure={selectedDeparture}
          destination={selectedDestination}
          routeGeometry={routeInfo?.geometry}
          loading={loading}
          steps={routeSteps}
        />
      </div>
      {/*  Distance, duration and CO2 of each step */}
      {routeSteps.length > 0 && (
        <div className={styles.stepsContainer}>
          <h2 className={styles.stepsTitle}>Trip steps</h2>
          <ol className={styles.stepsList}>
            {routeSteps.map((step, idx) => (
              <li key={idx} className={styles.stepItem}>
                <span className={styles.stepMode}>{getModeIcon(step.mode)} {capitalize(step.mode)}</span>
                <span className={styles.stepDesc}>{step.description}</span>
                {step.distance != null && (
                  <span className={styles.stepDistance}>{formatDistance(step.distance)}</span>
                )}
                <span className={styles.stepDuration}>{formatDuration(step.duration)}</span>
                <span className={styles.stepCO2}>{step.co2} g CO₂</span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}