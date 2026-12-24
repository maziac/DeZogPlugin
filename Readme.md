# Important Note

Since some time the DeZogPlugin is now integrated into CSpect.
The most recent sources are kept in [CSpectPlugins](https://github.com/mikedailly/CSpectPlugins).
Up to, at least CSpect v2.19.0.3, there have been only cosmetic changes.
Anyhow please use the CSpectPlugins repo for changes and pull request.
This repo here is only for reference.


# DeZog CSpect Plugin

This Dezog CSpect Plugin allows to connect [DeZog](https://github.com/maziac/DeZog) with [CSpect](http://www.cspect.org).
I.e. you can use the DeZog IDE and run/debug your program in CSpect.

**Note: DeZogPlugin 3.0.0 and later work only together with DeZog >= 3.8.0.**

This plugin establishes a listening socket.
DeZog will connect to this socket when a debug session is started.


# Functionality

The plugin supports DZRP v2.2.0. With the following functionality:
- Continue/StepInto/StepOver/StepOut
- Get memory content
- Get register content
- Setting breakpoints
- Setting interrupt enable flag
- Get sprite patterns and attributes


# Plugin Installation

The plugin can be compiled with Visual Studio (19). It has been built with VS on a Mac.

You can find the precompiled DLL [here](https://github.com/maziac/DeZogPlugin/releases).

Place the DeZogPlugin.dll in the root directory of CSpect (i.e. at the same level as the CSpect.exe program).
Once you start CSpect it will automatically start the plugin.
If everything works well you will see a message in the console: "DeZog plugin started."

The plugin per default uses socket port 11000. If this is occupied on your system you can change it, see [Socket Configuration](#socket-configuration).

For the DeZog configuration see [DeZog](https://github.com/maziac/DeZog).
Basically you need to create a launch.json with and set the port (if different from default).

You can start CSpect without any (Z80) program. The program is being transferred by DeZog when the debug session is started.

If you use CSpect under macOS or Linux you need to install Mono.
A typical commandline to start CSpect looks like:
~~~
mono CSpect.exe -w4 -zxnext -nextrom -exit -brk -tv
~~~


# Build

If the Plugin.dll changes, a new version of CSpect the DeZog plugin needs to be recompiled.
Therefore the Plugin.dll needs to be referenced inside the DeZog plugin project.
In the CSpect directory a link can be made (ln) to the dll, so it is not required each time to copy the dll.
(Note: a macOS link via desktop is not working, use commandline "ln -s".)

## GitHub Action

The action [Build](.github/workflows/build.yml) builds the plugin on Windows (the same DLL works also with Mono on macOS and Linux).
It runs

- on each push to main or to a release/... branch and for pull requests: builds these sources against the latest public CSpect version.
- once a day: looks for a new public version on the [CSpect page](https://mdf200.itch.io/cspect). If there is one, the last release is built again.
- manually ("Run workflow"): like a push or, with the option "Look for a new CSpect version", like the daily run.

The DLL can be downloaded as artifact of the action run. [Releases](https://github.com/maziac/DeZogPlugin/releases) are created automatically, see [Versions and releases](#versions-and-releases).

To download CSpect the action requires an itch.io API key. It is created in the [itch.io settings](https://itch.io/user/settings/api-keys) and has to be stored in the GitHub repository as action secret `ITCHIO_API_KEY`.

## Versions and releases

The version is set in Properties/AssemblyInfo.cs, in AssemblyVersion (only the numbers) and in AssemblyInformationalVersion (with the suffix).
The suffix decides what happens on a push to main:

| Version | Example | On push |
|---|---|---|
| with -dev | 3.1.0-dev | Build only, no release |
| with -rc and a number | 3.1.0-rc1 | Pre-release |
| without suffix | 3.1.0 | Release |

A version is released only once and only if it is higher than the already released versions. Otherwise the plugin is just built and the action shows a warning.
The release notes are taken from the section of the version in Changelog.md (e.g. "## 3.1.0"). It is mandatory for a release. A release candidate uses the section of the final version if it does not have its own.

### New CSpect version

If there is a new public CSpect version, the action takes the sources of the last release (not of main), increments the 3rd number and releases it, e.g. 3.0.0 -> 3.0.1.
So unfinished features on main are never part of it. Release candidates are not rebuilt.
The new number and its changelog entry are only stored in the tag of the release (e.g. v3.0.1), not in main.

The action only checks that the plugin can be built. Please test it shortly with the new CSpect version.

### Workflow

1. After a release set the version on main to the next one, e.g. 3.1.0-dev, and add a section "## 3.1.0" to Changelog.md.
2. Develop on main. New CSpect versions lead to 3.0.1, 3.0.2, etc. in the meantime.
3. Optional: set 3.1.0-rc1, 3.1.0-rc2, etc. to let others test it.
4. Set the version to 3.1.0. After the push it is released. From now on this version is rebuilt for new CSpect versions.

### Bugfix for the last release

If the last release needs a fix while main already contains new features (e.g. because it cannot be built anymore with a new CSpect version), use a maintenance branch:

1. Create the branch from the tag of the last release. The name has to be release/ with the first 2 numbers, e.g. for v3.0.1:
~~~
git fetch --tags
git switch -c release/3.0 v3.0.1
git checkout main -- .github
~~~
The last line takes over the current action. GitHub does not allow a release with a different one than on main.
2. Fix the problem, increment the 3rd number (here: 3.0.2) and add a section to Changelog.md.
3. Push the branch. The action releases the version.
4. Take over the fix to main.

## Release vs. Debug build

There is not much difference in the builds. The Debug build is 22kB in size the Release build is 20kB. Also performance shouldn't make much difference.


# Socket Usage

## Socket Configuration

The DeZog plugin starts to listen for a socket connection on startup at port 11000.
You can change the used port by providing a different port number in the DeZogPlugin.dll.config file.
The DeZogPlugin.dll.config is placed in the same directory as the DeZogPlugin.dll or Cspect.exe.

Here is an examle DeZogPlugin.dll.config:
~~~
<?xml version="1.0" encoding="utf-8"?>
<Settings xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
    <Port>11000</Port>
</Settings>
~~~

Note: If you use the default port 11000 you can even omit the DeZogPlugin.dll.config file.


## Socket Protocol

Please see [DZRP-DeZog Remote Protocol](https://github.com/maziac/DeZog/blob/master/design/DeZogProtocol.md).



# Acknowledgements

The plugin is based on the example plugin from Mike Dailly's [CSpect](http://www.cspect.org).
It also uses some code from Threetwosevensixseven's [CSpectPlugins](https://github.com/Threetwosevensixseven/CSpectPlugins).



