import { render, screen } from '@testing-library/react';
import AboutUsPage from '../page';
import '@testing-library/jest-dom';

describe('AboutUsPage', () => {
  test('renders the About Us page with all sections', () => {
    render(<AboutUsPage />);

    // The main title is rendered
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('About Us');

    // The sections are rendered
    expect(screen.getByRole('heading', { level: 2, name: 'Project' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Our Team' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Our Professors' })).toBeInTheDocument();

    // The team members are rendered
    const redactedElements = screen.getAllByText('[REDACTED]');
    expect(redactedElements.length).toBeGreaterThan(0);

    // The roles are shown
    expect(screen.getByText('Frontend and Backend Developer')).toBeInTheDocument();
    expect(screen.getByText('VM Specialist')).toBeInTheDocument();
    expect(screen.getByText('UI/UX Designer')).toBeInTheDocument();
    expect(screen.getByText('VM and Frontend Developer')).toBeInTheDocument();
    expect(screen.getByText('Backend Developer')).toBeInTheDocument();
    expect(screen.getByText('Database Specialist')).toBeInTheDocument();

    // The professors' roles are shown
    expect(screen.getByText('Course lead, organisation, support')).toBeInTheDocument();
    expect(screen.getByText('Database support')).toBeInTheDocument();
    expect(screen.getByText('Web programming support')).toBeInTheDocument();
  });
});