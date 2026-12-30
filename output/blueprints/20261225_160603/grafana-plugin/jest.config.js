module.exports = {
  testEnvironment: "jsdom",
  transform: {
    "^.+\\.(ts|tsx)$": [
      "ts-jest",
      { tsconfig: "./tsconfig.json", diagnostics: false },
    ],
  },
  testMatch: ["**/*.test.ts", "**/*.test.tsx"],
  moduleFileExtensions: ["ts", "tsx", "js", "jsx", "json"],
  setupFilesAfterEnv: ["<rootDir>/jest.setup.js"],
  transformIgnorePatterns: ["node_modules"],
  moduleNameMapper: {
    "^@grafana/data$": "<rootDir>/__mocks__/grafana-data.js",
    "^@grafana/ui$": "<rootDir>/__mocks__/grafana-ui.js",
  },
};
