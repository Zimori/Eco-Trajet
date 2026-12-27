import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import AddressField from '../AddressField';
import { searchPlaces, type Suggestion } from '@/lib/geocode';

jest.mock('@/lib/geocode', () => ({ searchPlaces: jest.fn() }));
const search = searchPlaces as jest.Mock;

const paris = { label: 'Paris, France', x: 2.35, y: 48.85 };
const lyon = { label: 'Lyon, France', x: 4.83, y: 45.76 };
const onSelect = jest.fn();

async function typeAndSearch(text = 'France') {
  const user = userEvent.setup();
  render(<AddressField label="Departure" onSelect={onSelect} />);
  const input = screen.getByRole('combobox', { name: 'Departure' });
  await user.type(input, `${text}{Enter}`);
  return { user, input };
}

beforeEach(() => {
  Element.prototype.scrollIntoView = jest.fn(); // missing from jsdom
  onSelect.mockReset();
  search.mockReset().mockResolvedValue([paris, lyon]);
});

test('Enter searches once and shows the places', async () => {
  const { input } = await typeAndSearch('Paris');
  expect(await screen.findAllByRole('option')).toHaveLength(2);
  expect(input).toHaveAttribute('aria-expanded', 'true');
  expect(search.mock.calls).toEqual([['Paris']]);
});

test('the arrows and Enter pick a place', async () => {
  const { user, input } = await typeAndSearch();
  await screen.findAllByRole('option');
  await user.keyboard('{ArrowDown}{ArrowDown}');
  const second = screen.getByRole('option', { name: lyon.label });
  expect(second).toHaveAttribute('aria-selected', 'true');
  expect(input).toHaveAttribute('aria-activedescendant', second.id);

  await user.keyboard('{Enter}');
  expect(onSelect).toHaveBeenLastCalledWith(lyon);
  expect(input).toHaveValue(lyon.label);
  expect(screen.queryByRole('option')).not.toBeInTheDocument();
  expect(search).toHaveBeenCalledTimes(1);
});

test('Escape and leaving the field close the list', async () => {
  const { user, input } = await typeAndSearch();
  await screen.findAllByRole('option');
  await user.click(document.body);
  expect(screen.queryByRole('option')).not.toBeInTheDocument();
  await user.click(input);
  expect(screen.getAllByRole('option')).toHaveLength(2);
  await user.keyboard('{Escape}');
  expect(screen.queryByRole('option')).not.toBeInTheDocument();
});

test('drops the results of a text that changed meanwhile', async () => {
  let answer: (places: Suggestion[]) => void = () => {};
  search.mockReturnValue(new Promise<Suggestion[]>((resolve) => { answer = resolve; }));
  const { user, input } = await typeAndSearch('Paris');
  await user.type(input, ' 12');
  answer([paris]);
  await waitFor(() => expect(screen.getByRole('button')).toBeEnabled());
  expect(screen.queryByRole('option')).not.toBeInTheDocument();
});

test('says when nothing is found or the search fails', async () => {
  search.mockResolvedValueOnce([]);
  const { user } = await typeAndSearch('zzz');
  expect(await screen.findByText('No place found.')).toBeInTheDocument();

  jest.spyOn(console, 'error').mockImplementation(() => {});
  search.mockRejectedValueOnce(new Error('offline'));
  await user.keyboard('{Enter}');
  expect(await screen.findByText(/search is unavailable/)).toBeInTheDocument();
});
