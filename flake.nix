{
  description = "Fluent themes for Kvantum (Qt/KDE)";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs { inherit system; }));

      mkTheme =
        pkgs:
        pkgs.lib.makeOverridable (
          {
            pname,
            themes,
            tweaks ? [ ],
          }:
          let
            checkTweaks = pkgs.lib.checkListOfEnum "${pname}: tweaks" [ "solid" ] tweaks;
            hasSolid = builtins.elem "solid" tweaks;
          in
          checkTweaks (
            pkgs.stdenvNoCC.mkDerivation {
              inherit pname;
              version = if self ? shortRev then self.shortRev else self.dirtyShortRev or "unstable";
              src = self;

              nativeBuildInputs = pkgs.lib.optional hasSolid pkgs.python3;

              installPhase = ''
                runHook preInstall
                ${pkgs.lib.concatMapStringsSep "\n" (theme: ''
                  install -d $out/share/Kvantum/${theme}
                  cp -r ${theme}/. $out/share/Kvantum/${theme}/
                  rm -f $out/share/Kvantum/${theme}/.directory
                  install -d $out/share/color-schemes
                  for scheme in ${theme}/*.colors; do
                    [ -e "$scheme" ] || continue
                    install -m644 "$scheme" $out/share/color-schemes/
                  done
                '') themes}
                ${pkgs.lib.optionalString hasSolid ''
                  python3 ${./scripts/apply-tweaks.py} --tweak solid $out/share/Kvantum
                ''}
                runHook postInstall
              '';

              meta = {
                description = "Fluent theme for Kvantum";
                homepage = "https://github.com/Luwx/Fluent-kvantum";
                license = pkgs.lib.licenses.gpl3Plus;
                platforms = pkgs.lib.platforms.all;
              };
            }
          )
        );

    in
    {
      packages = forAllSystems (pkgs: {
        default = mkTheme pkgs {
          pname = "kvantum-theme-fluent";
          themes = [
            "Fluent-Dark"
            "Fluent-Light"
          ];
        };
        fluent-dark = mkTheme pkgs {
          pname = "kvantum-theme-fluent-dark";
          themes = [ "Fluent-Dark" ];
        };
        fluent-light = mkTheme pkgs {
          pname = "kvantum-theme-fluent-light";
          themes = [ "Fluent-Light" ];
        };
      });

      overlays.default = final: prev: {
        kvantum-theme-fluent = self.packages.${final.system}.default;
        kvantum-theme-fluent-dark = self.packages.${final.system}.fluent-dark;
        kvantum-theme-fluent-light = self.packages.${final.system}.fluent-light;
      };

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
