# Builds-only graphics research

Last reviewed: 2026-11-27

## Goal

Make player-built Fortnite structures look low-detail / "potato" while leaving the rest of the game visually unchanged.

## Finding: no verified supported builds-only switch

The sources reviewed so far do not document a supported setting that targets only player-built structures.

### NVIDIA texture LOD bias is not builds-only

NVIDIA driver texture LOD bias changes texture mip-level selection for a game profile. It is not aware of Fortnite object categories such as player builds, terrain, skins, or props. A driver profile therefore cannot selectively target builds.

A commonly circulated "potato" recipe uses positive texture LOD bias and reduced anisotropic filtering. These are broad texture-sampling changes, not a builds-only effect. One recent technical write-up also reports that the driver LOD override is ineffective on DX12/Vulkan because the application controls sampler state; Fortnite commonly uses DX12. Treat compatibility claims as dependent on the rendering mode and driver.

### Fortnite's supported options are global

Epic's support guidance documents global quality presets, 3D resolution, Performance Mode, and anti-aliasing / super-resolution options. These affect the overall rendered game, not only player-built structures.

## Safety decision

This project will not:
- replace or patch Fortnite asset / pak files;
- inject code into Fortnite or read/write its process memory;
- bypass or interfere with anti-cheat;
- install unknown executables or run remote PowerShell scripts;
- label global driver changes as "builds-only".

## What would count as proof

A candidate method must:
1. identify only player-built structure materials or assets;
2. leave terrain, skins, weapons, props, and the HUD unchanged;
3. work in a normal supported game launch;
4. be reversible with a verified backup / restore path;
5. be tested in a private Creative session and checked after a game update.

Until those conditions are met, the app should remain a local preset and backup workspace. It must not show an enabled Apply button for a builds-only effect.

## Sources

- Epic Games Support — [How do I fix graphic issues for Fortnite?](https://www.epicgames.com/help/c-34254770/c-38015632/a14140539?lang=en-US)
- Epic Games Support — [How to enable Anti-Aliasing or Super Resolution in Fortnite on PC?](https://www.epicgames.com/help/c-34254770/c-37371353/a20987201?lang=en-US)
- NVIDIA Profile Inspector research — [Fortnite profile notes](https://nvprofileinspector.com/games/fortnite/)
- NVIDIA texture filtering reference — [Texture LOD bias](https://nvprofileinspector.com/settings/?g=1)
- Community project documentation — [unknownutility decisions](https://github.com/unknownaimer/unknownutility/blob/main/docs/DECISIONS.md) (useful technical lead, not an official Epic or NVIDIA guarantee)

## Next development step

Add robust workspace backup import / restore and a read-only research panel. Keep all game-changing controls disabled until a builds-only method is independently verified.
