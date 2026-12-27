import { render, screen } from '@testing-library/react';
import Header from '../Header';
import '@testing-library/jest-dom';
import React from 'react';

jest.mock('next/image', () => ({
  __esModule: true,
  // A plain element: next/image needs the Next.js runtime
  default: (props: Record<string, unknown>) => {
    return React.createElement('img', { ...props });
  },
}));

jest.mock('next/link', () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => <a href={href}>{children}</a>, // Mock Link
}));

describe('Header', () => {
  test('renders navigation links', () => {
    render(<Header />);

    expect(screen.getByText(/Try our calculations/i)).toBeInTheDocument();
    expect(screen.getByText(/Why It Matters/i)).toBeInTheDocument();
    expect(screen.getByText(/About Us/i)).toBeInTheDocument();
    expect(screen.queryByText(/Sign In/i)).not.toBeInTheDocument();
    expect(screen.getByRole('checkbox', { name: /page styles/i })).toBeInTheDocument();
  });
});
