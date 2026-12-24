using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading.Tasks;
using Plugin;


namespace DeZogPlugin
{
    // **************************************************************************************************************************************
    /// <summary>
    ///     The plugin implements a socket to communicate with[DeZog](https://github.com/maziac/DeZog).
    ///     The received commands are executed and control the CSpect debugger.
    /// </summary>
    // **************************************************************************************************************************************
    public class Main : iPlugin
    {

        public static string ProgramName;
        public static iCSpect CSpect;
        public static Settings Settings;


        // ******************************************************************************************
        /// <summary>
        ///     Initialization.Called by CSpect.
        ///     Returns a list with the ports to be registered.
        /// </summary>
        /// <param name="_CSpect"></param>
        /// <returns>
        ///     List of IO interface commands
        /// </returns>
        // ******************************************************************************************
        public List<sIO> Init(iCSpect _CSpect)
        {
            string version = GetVersion();
            ProgramName = typeof(Main).Assembly.GetName().Name;
            ProgramName += " v" + version;
            string dzrpVersion = Commands.GetDzrpVersion();

            CSpect = _CSpect;

            // Read settings file (port)
            Settings = Settings.Load();
            Log.Enabled = Settings.LogEnabled;

            Log.WriteLine("v{0} (built against CSpect {1}) started. DZRP v{2}. Logging {3}. ", version, GetCSpectBuildVersion(), dzrpVersion, Log.Enabled? "enabled" : "disabled");

            // Is called by CSpect, i.e. no Tick() can happen in parallel
            Commands.Reset();
            //Server.Listen(Settings.Port);
            CSpectSocket.Port = Settings.Port;
            CSpectSocket.StartListening();

            // No ports
            List<sIO> ports = new List<sIO>();
            return ports;
        }


        // ******************************************************************************************
        /// <summary>
        ///     Returns the full plugin version, e.g. "3.1.0-dev". It is set in AssemblyInfo.cs.
        /// </summary>
        // ******************************************************************************************
        static string GetVersion()
        {
            return typeof(Main).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>().InformationalVersion;
        }


        // ******************************************************************************************
        /// <summary>
        ///     Returns the CSpect version the plugin was built against (not the running version).
        ///     It is set in DeZogPlugin.csproj.
        /// </summary>
        // ******************************************************************************************
        static string GetCSpectBuildVersion()
        {
            return typeof(Main).Assembly.GetCustomAttributes<AssemblyMetadataAttribute>()
                .FirstOrDefault(a => a.Key == "CSpectVersion")?.Value ?? "unknown";
        }


        // ******************************************************************************************
        /// <summary>
        ///     Returns the name of the plugin. Required since CSpect 4.
        ///     Note: is 'virtual' to be found by CSpect no matter against which Plugin.dll it was built.
        /// </summary>
        // ******************************************************************************************
        public virtual string GetName()
        {
            return "DeZog";
        }


        // ******************************************************************************************
        /// <summary>
        ///     Returns a short description of the plugin. Required since CSpect 4.
        /// </summary>
        // ******************************************************************************************
        public virtual string GetDescription()
        {
            return "Connects CSpect to the DeZog debugger (VS Code).";
        }


        // ******************************************************************************************
        /// <summary>
        ///     Called by CSpect to quit the plugin.
        /// </summary>
        // ******************************************************************************************
        public void Quit()
        {
            // If the program is stopped the socket is closed anyway.
            Log.WriteLine("Terminated.");
        }


        // ******************************************************************************************
        /// <summary>
        ///     Called every frame. I.e. interrupt.
        ///     The Z80 emulation stands still during this call. Therefore all commands
        ///     received from DeZog are executed here.
        /// </summary>
        // ******************************************************************************************
        public void Tick()
        {
            bool expectCommand = Commands.Tick();
            TickQueue.Process(expectCommand);
        }

        // ******************************************************************************************
        /// <summary>
        ///     Called once an OS emulator frame - do all UI rendering, opening windows etc here.
        /// </summary>
        // ******************************************************************************************
        public void OSTick()
        {
        }

        // ******************************************************************************************
        /// <summary>
        ///     Unused.
        /// </summary>
        /// <param name="_type"></param>
        /// <param name="_port"></param>
        /// <param name="_id"></param>
        /// <param name="_value"></param>
        /// <returns></returns>
        // ******************************************************************************************
        public bool Write(eAccess _type, int _port, int _id, byte _value)
        {
            return true;
        }


        // ******************************************************************************************
        /// <summary>
        ///     Unused
        /// </summary>
        /// <param name="_type"></param>
        /// <param name="_port"></param>
        /// <param name="_id"></param>
        /// <param name="_isvalid"></param>
        /// <returns></returns>
        // ******************************************************************************************
        public byte Read(eAccess _type, int _port, int _id, out bool _isvalid)
        {
            _isvalid = false;
            return 0;
        }


        // ******************************************************************************************
        /// <summary>
        ///     Called whenever a key is pressed.
        /// </summary>
        /// <param name="_id">The key id.</param>
        /// <returns>true if the plugin handled the key.</returns>
        // ******************************************************************************************
        public bool KeyPressed(int _id)
        {
            // Not used
            return false;
        }

        // ******************************************************************************************
        /// <summary>
        ///     Called when the machine is reset.
        /// </summary>
        // ******************************************************************************************
        public void Reset()
        {
            // Not used
        }

    }
}


