// Mock for @grafana/ui — used by ConfigEditor.tsx and QueryEditor.tsx
const React = require("react");

const Form = ({ children, onSubmit }) => {
  const handleSubmit = (e) => {
    e.preventDefault();
    if (onSubmit) onSubmit(e);
  };
  return React.createElement("form", { onSubmit: handleSubmit }, children);
};

const FormControl = ({ children }) => React.createElement("div", null, children);
const FormLabel = ({ children }) => React.createElement("label", null, children);
const FormError = ({ children }) => React.createElement("div", null, children);
const Button = ({ children, disabled, onClick, type }) =>
  React.createElement("button", { disabled, onClick: onClick || undefined, type }, children);
const Input = ({ value, onChange, type, placeholder, min, ...rest }) =>
  React.createElement("input", {
    value,
    onChange: (e) => onChange && onChange(e),
    type,
    placeholder,
    min,
    ...rest,
  });
const Select = ({ value, onChange, children }) =>
  React.createElement(
    "select",
    { value, onChange: (e) => onChange && onChange(e.target.value) },
    children
  );
const SearchableSelect = ({ options, value, onChange, allowClear }) =>
  React.createElement(
    "select",
    { value, onChange: (e) => onChange && onChange(e.target.value) },
    options.map((o) => React.createElement("option", { key: o.value, value: o.value }, o.label))
  );
const Stack = ({ gap, children }) => React.createElement("div", null, children);
const Switch = ({ checked, onChange }) =>
  React.createElement("input", { type: "checkbox", checked, onChange });
const Alert = ({ children }) => React.createElement("div", null, children);
const FormHint = ({ children }) => React.createElement("small", null, children);

module.exports = {
  Form,
  FormControl,
  FormLabel,
  FormError,
  Button,
  Input,
  Select,
  SearchableSelect,
  Stack,
  Switch,
  Alert,
  FormHint,
  default: {
    Form,
    FormControl,
    FormLabel,
    FormError,
    Button,
    Input,
    Select,
    SearchableSelect,
    Stack,
    Switch,
    Alert,
    FormHint,
  },
};
