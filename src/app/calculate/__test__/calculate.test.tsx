/**
 * @jest-environment jsdom
 */
import { act, render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import '@testing-library/jest-dom';
import CalculatePage from '../page';
import { searchPlaces } from '@/lib/geocode';
import { calculateMultimodalRoutes } from '@/lib/routeService';

jest.mock('next/dynamic', () => () => function MapStub() { return <div data-testid="map-component" />; });

jest.mock('@/lib/geocode', () => ({ searchPlaces: jest.fn() }));
const search = searchPlaces as jest.Mock;

jest.mock('@/lib/routeService', () => ({
  calculateMultimodalRoutes: jest.fn(),
}));

const route = {
  distance: 10000, duration: 3600, co2Emissions: 500, label: 'Multimodal',
  geometry: { type: 'LineString', coordinates: [] }, steps: [],
};

async function pick(field: string, text: string, label: string) {
  search.mockResolvedValueOnce([{ label, x: 2, y: 48 }]);
  const input = screen.getByLabelText(field);
  fireEvent.change(input, { target: { value: text } });
  fireEvent.submit(input); // what pressing Enter does in a form
  fireEvent.mouseDown(await screen.findByText(label));
}

beforeEach(() => {
  search.mockReset();
  (calculateMultimodalRoutes as jest.Mock).mockResolvedValue([route]);
});

test('the summary shows the distance, duration and CO₂ of the route', async () => {
  render(<CalculatePage />);
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  expect(await screen.findByTestId('distance-value')).toHaveTextContent('10.0 km');
  expect(screen.getByTestId('duration-value')).toHaveTextContent('1h 0min');
  expect(screen.getByTestId('emissions-value')).toHaveTextContent('500 g');
});

test('editing an address clears the previous route', async () => {
  render(<CalculatePage />);
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  expect(await screen.findByText('Route Information')).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText('Departure'), { target: { value: 'Marseille' } });
  await waitFor(() => expect(screen.queryByText('Route Information')).not.toBeInTheDocument());
});

test('ignores the answer for a trip that changed meanwhile', async () => {
  let answerFirst: (routes: unknown[]) => void = () => {};
  (calculateMultimodalRoutes as jest.Mock)
    .mockReturnValueOnce(new Promise((resolve) => { answerFirst = resolve; }))
    .mockResolvedValueOnce([{ ...route, label: 'Second trip' }]);
  render(<CalculatePage />);
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  await pick('Destination', 'Lille', 'Lille, France');
  expect(await screen.findByTestId('mode-value')).toHaveTextContent('Second trip');
  await act(async () => answerFirst([{ ...route, label: 'First trip' }]));
  expect(screen.getByTestId('mode-value')).toHaveTextContent('Second trip');
});

test('picking another itinerary switches the summary', async () => {
  const train = { ...route, label: 'Train + car', duration: 7200, co2Emissions: 2000 };
  const car = { ...route, label: 'Car only', duration: 14400, co2Emissions: 74000 };
  (calculateMultimodalRoutes as jest.Mock).mockResolvedValue([train, car]);
  render(<CalculatePage />);
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  expect(await screen.findByTestId('mode-value')).toHaveTextContent('Train + car');

  fireEvent.click(screen.getByRole('button', { name: 'Select Car only' }));
  expect(screen.getByTestId('mode-value')).toHaveTextContent('Car only');
  expect(screen.getByTestId('emissions-value')).toHaveTextContent('74.0 kg');
});

test('each step shows its label, distance, duration and CO₂', async () => {
  const step = { mode: 'car', description: 'Drive to your destination', distance: 462500, duration: 17700, co2: 73993 };
  (calculateMultimodalRoutes as jest.Mock).mockResolvedValue([{ ...route, label: 'Car only', steps: [step] }]);
  render(<CalculatePage />);
  await pick('Departure', 'Paris', 'Paris, France');
  await pick('Destination', 'Lyon', 'Lyon, France');
  const items = within((await screen.findByText('Trip steps')).parentElement!).getAllByRole('listitem');
  expect(items).toHaveLength(1);
  expect(items[0]).toHaveTextContent('🚗 CarDrive to your destination462.5 km4h 55min74.0 kg CO₂');
});
