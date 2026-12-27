import { render, screen } from '@testing-library/react';
import AboutUsPage from '../page';
import '@testing-library/jest-dom';

test('about page says what the project is and where it comes from', () => {
  render(<AboutUsPage />);

  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('About');
  expect(screen.getByRole('heading', { level: 2, name: 'Project' })).toBeInTheDocument();
  expect(screen.getByRole('heading', { level: 2, name: 'How it started' })).toBeInTheDocument();
  expect(screen.getByText(/began as a university group project/)).toBeInTheDocument();
});
