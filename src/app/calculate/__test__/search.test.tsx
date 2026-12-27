/**
 * @jest-environment jsdom
 */
// Renders the real calculate page (calculate.test.tsx only tests a mocked copy).
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import '@testing-library/jest-dom';
import CalculatePage from '../page';
import { calculateMultimodalRoutes } from '@/lib/routeService';

jest.mock('next/dynamic', () => () => function MapStub() { return <div data-testid="map-component" />; });

const search = jest.fn();
jest.mock('leaflet-geosearch', () => ({
  OpenStreetMapProvider: jest.fn().mockImplementation(() => ({ search })),
}));

jest.mock('@/lib/routeService', () => ({
  calculateMultimodalRoutes: jest.fn(),
}));

const route = {
  distance: 10000, duration: 3600, co2Emissions: 500, label: 'Multimodal',
  geometry: { type: 'LineString', coordinates: [] }, steps: [],
};

async function pick(placeholder: string, text: string, label: string) {
  search.mockResolvedValueOnce([{ label, x: 2, y: 48 }]);
  const input = screen.getByPlaceholderText(placeholder);
  fireEvent.change(input, { target: { value: text } });
  fireEvent.submit(input); // what pressing Enter does in a form
  fireEvent.mouseDown(await screen.findByText(label));
}

// The geosearch provider is loaded in an effect; wait for it before typing.
async function renderPage() {
  render(<CalculatePage />);
  await waitFor(() => expect(jest.requireMock('leaflet-geosearch').OpenStreetMapProvider).toHaveBeenCalled());
}

beforeEach(() => {
  search.mockReset();
  (calculateMultimodalRoutes as jest.Mock).mockResolvedValue([route]);
});

test('Enter in an address field searches', async () => {
  await renderPage();
  search.mockResolvedValueOnce([{ label: 'Paris, France', x: 2.35, y: 48.85 }]);
  const input = screen.getByPlaceholderText('Departure');
  fireEvent.change(input, { target: { value: 'Paris' } });
  fireEvent.submit(input);
  expect(await screen.findByText('Paris, France')).toBeInTheDocument();
  expect(search).toHaveBeenCalledWith({ query: 'Paris' });
});

test('editing an address clears the previous route', async () => {
  await renderPage();
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  expect(await screen.findByText('Route Information')).toBeInTheDocument();

  fireEvent.change(screen.getByPlaceholderText('Departure'), { target: { value: 'Marseille' } });
  await waitFor(() => expect(screen.queryByText('Route Information')).not.toBeInTheDocument());
});

test('picking another itinerary switches the summary', async () => {
  const train = { ...route, label: 'Train + car', duration: 7200, co2Emissions: 2000 };
  const car = { ...route, label: 'Car only', duration: 14400, co2Emissions: 74000 };
  (calculateMultimodalRoutes as jest.Mock).mockResolvedValue([train, car]);
  await renderPage();
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  expect(await screen.findByTestId('mode-value')).toHaveTextContent('Train + car');

  fireEvent.click(screen.getByRole('button', { name: 'Select' }));
  expect(screen.getByTestId('mode-value')).toHaveTextContent('Car only');
  expect(screen.getByTestId('emissions-value')).toHaveTextContent('74000 g');
});

test('each step shows its label, distance, duration and CO₂', async () => {
  const step = { mode: 'car', description: 'Drive to your destination', distance: 462500, duration: 17700, co2: 73993 };
  (calculateMultimodalRoutes as jest.Mock).mockResolvedValue([{ ...route, label: 'Car only', steps: [step] }]);
  await renderPage();
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  const items = within((await screen.findByText('Trip steps')).parentElement!).getAllByRole('listitem');
  expect(items).toHaveLength(1);
  expect(items[0]).toHaveTextContent('🚗 CarDrive to your destination462.5 km4h 55min73993 g CO₂');
});
