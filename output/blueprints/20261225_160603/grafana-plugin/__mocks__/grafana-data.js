// Mock for @grafana/data — used by hooks and module.ts
module.exports = {
  useQuery: (options) => {
    return {
      data: null,
      isLoading: false,
      isError: false,
      refetch: jest.fn(),
    };
  },
  toDataFrame: (data) => data,
  FieldType: {
    time: "time",
    number: "number",
    string: "string",
  },
  getAppEvents: () => ({}),
  dateTime: () => ({}),
  default: {
    useQuery: (options) => ({ data: null, isLoading: false, isError: false, refetch: jest.fn() }),
    toDataFrame: (data) => data,
    FieldType: { time: "time", number: "number", string: "string" },
    getAppEvents: () => ({}),
    dateTime: () => ({}),
  },
};
