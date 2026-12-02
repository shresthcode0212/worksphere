import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';

function Welcome() {
  return <h1>Welcome to WorkSphere</h1>;
}

describe('Welcome component', () => {
  it('displays the welcome message', () => {
    render(<Welcome />);

    expect(screen.getByRole('heading', { name: 'Welcome to WorkSphere' })).toBeInTheDocument();
  });
});
