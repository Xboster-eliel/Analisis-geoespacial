import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryProps {
  resetKey?: string;
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error?.message || "Error inesperado al renderizar la vista.",
    };
  }

  componentDidUpdate(prevProps: ErrorBoundaryProps): void {
    if (this.state.hasError && prevProps.resetKey !== this.props.resetKey) {
      this.setState({ hasError: false, message: "" });
    }
  }

  componentDidCatch(_error: Error, _info: ErrorInfo): void {
    // Handled gracefully in UI state
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div className="card" role="alert">
          <h2>No fue posible renderizar el módulo seleccionado</h2>
          <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
            {this.state.message}
          </p>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => this.setState({ hasError: false, message: "" })}
          >
            Reintentar carga
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
