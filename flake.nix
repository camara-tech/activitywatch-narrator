{
  description = "ActivityWatch Narrator - Generate narrative summaries from ActivityWatch data using local LLMs";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        
        python = pkgs.python313;
        
        pythonPackages = python.pkgs;
        
        # Development dependencies
        devDependencies = with pythonPackages; [
          # Core dependencies
          click
          typer
          httpx
          pydantic
          python-dateutil
          rich
          tomli
          fastapi
          uvicorn
          mcp
          typing-extensions
          
          # Development dependencies  
          pytest
          pytest-asyncio
          pytest-cov
          pytest-mock
          hypothesis
          black
          isort
          mypy
          ruff
          
          # Additional development tools
          pip
          setuptools
          wheel
          build
        ];

        aw-narrator = pythonPackages.buildPythonPackage rec {
          pname = "aw-narrator";
          version = "0.1.0";
          
          src = ./.;
          format = "pyproject";

          nativeBuildInputs = with pythonPackages; [
            hatchling
          ];

          propagatedBuildInputs = with pythonPackages; [
            click
            typer
            httpx  
            pydantic
            python-dateutil
            rich
            tomli
            typing-extensions
            fastapi
            uvicorn
            mcp
          ];

          checkInputs = with pythonPackages; [
            pytest
            pytest-asyncio
            pytest-cov
            pytest-mock
            hypothesis
          ];

          pythonImportsCheck = [ "aw_narrator" ];

          meta = with pkgs.lib; {
            description = "Generate narrative summaries from ActivityWatch data using local LLMs";
            homepage = "https://github.com/activitywatch/aw-narrator";
            license = licenses.mit;
            maintainers = [ ];
          };
        };

      in
      {
        packages.default = aw-narrator;
        packages.aw-narrator = aw-narrator;

        devShells.default = pkgs.mkShell {
          buildInputs = [
            python
          ] ++ devDependencies ++ [
            # Additional development tools
            pkgs.git
            pkgs.pre-commit
          ];
          
          # Ensure Python can find the packages and show welcome message
          shellHook = ''
            export PYTHONPATH="${python.pkgs.makePythonPath devDependencies}:$PYTHONPATH"
            echo "🚀 ActivityWatch Narrator Development Environment"
            echo "Python: $(python --version)"
            echo "Available commands:"
            echo "  - python -m aw_narrator.cli.main  # Run the CLI"
            echo "  - pytest                         # Run tests"
            echo "  - black .                        # Format code"
            echo "  - mypy src/                      # Type checking"
            echo "  - ruff check .                   # Linting"
            echo ""
            
            # Set up Python path for development (include both src and project root for tests)
            export PYTHONPATH="$PWD/src:$PWD:$PYTHONPATH"
            
            # Create __pycache__ and other directories that might be needed
            mkdir -p .pytest_cache
            mkdir -p .mypy_cache
            mkdir -p .coverage
          '';

          # Environment variables
          PYTHONPATH = "${toString ./.}/src:${toString ./.}";
          PYTHONDONTWRITEBYTECODE = "1";
        };

        # Formatter for `nix fmt`
        formatter = pkgs.nixpkgs-fmt;
      });
}
