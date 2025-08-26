{pkgs ? import <nixpkgs> {}}: let
  libraryPath = with pkgs;
    lib.makeLibraryPath [
      stdenv.cc.cc
      pkgs.expat
    ];
in
  pkgs.mkShell {
    buildInputs = [
      pkgs.python3
      pkgs.uv
      pkgs.expat
    ];

    shellHook = ''
      export "LD_LIBRARY_PATH=$LD_LIBRARY_PATH:${libraryPath}"
    '';
  }
