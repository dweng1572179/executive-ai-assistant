/**
 * Sanity test to verify Jest infrastructure is working
 */

describe('Test Infrastructure', () => {
  it('should run basic Jest test', () => {
    expect(true).toBe(true);
  });

  it('should perform basic arithmetic', () => {
    expect(2 + 2).toBe(4);
  });

  it('should handle async operations', async () => {
    const promise = Promise.resolve('success');
    await expect(promise).resolves.toBe('success');
  });

  it('should handle objects', () => {
    const obj = { name: 'test', value: 123 };
    expect(obj).toHaveProperty('name');
    expect(obj.name).toBe('test');
  });

  it('should handle arrays', () => {
    const arr = [1, 2, 3, 4, 5];
    expect(arr).toHaveLength(5);
    expect(arr).toContain(3);
  });
});

describe('Date and Time', () => {
  it('should create new Date objects', () => {
    const date = new Date('2025-10-29T14:00:00Z');
    expect(date).toBeInstanceOf(Date);
    expect(date.getUTCHours()).toBe(14); // Use UTC to avoid timezone issues
  });

  it('should parse ISO strings', () => {
    const isoString = '2025-10-29T14:00:00Z';
    const date = new Date(isoString);
    expect(isNaN(date.getTime())).toBe(false);
  });
});
