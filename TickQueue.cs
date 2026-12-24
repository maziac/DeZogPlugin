using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;


namespace DeZogPlugin
{
    /**
     * Executes the DZRP commands inside CSpect's Tick().
     *
     * The commands are received in a socket thread, i.e. in parallel to the Z80 emulation.
     * If they were executed there, they would interfere with a running Z80 program:
     * both use e.g. the same nextreg select register, and changing a single Z80 register
     * means to read and write all of them.
     * While CSpect calls Tick() the Z80 emulation stands still. So everything that accesses
     * CSpect is passed to the Tick() by this class.
     *
     * Tick() is called only once per frame (20ms). DeZog sends the next command not before it
     * received the response to the previous one. To not require a complete frame for each
     * command, Tick() waits a short time for a following command.
     */
    public static class TickQueue
    {
        // The time to wait for a following command (in ms) if the Z80 is stopped.
        // Nothing is slowed down in this case.
        const int WAIT_STOPPED = 10;
        // The max. time (in ms) spent in one tick if the Z80 is stopped. CSpect should still react to the user.
        const int MAX_STOPPED = 100;

        // Same if the Z80 is running. This time is missing for the emulation, so it is short.
        const int WAIT_RUNNING = 2;
        const int MAX_RUNNING = 10;


        /** An action that waits for execution. */
        class Item
        {
            public Action Action;
            public Exception Error;
            public bool Done;
        }

        // Contains the actions to execute. Also used for locking.
        static readonly Queue<Item> Items = new Queue<Item>();


        /**
         * Executes the action in the next Tick() and waits until it is finished.
         * An exception inside the action is passed to the caller.
         * Must not be called from within Tick().
         */
        public static void Execute(Action action)
        {
            var item = new Item { Action = action };
            lock (Items)
            {
                Items.Enqueue(item);
                Monitor.PulseAll(Items);
                while (!item.Done)
                    Monitor.Wait(Items);
            }
            if (item.Error != null)
                throw new Exception(item.Error.Message, item.Error);
        }


        /**
         * Called by Tick(). Executes all waiting actions.
         * @param expectCommand true if a command is expected, e.g. because DeZog
         * has just been informed about a break. Then the first command is waited for as well.
         */
        public static void Process(bool expectCommand)
        {
            var stopwatch = Stopwatch.StartNew();
            bool wait = expectCommand;
            while (true)
            {
                bool running = Commands.IsCpuRunning();
                long maxTime = running ? MAX_RUNNING : MAX_STOPPED;
                if (stopwatch.ElapsedMilliseconds >= maxTime)
                    return;

                // Get next action
                Item item;
                lock (Items)
                {
                    if (Items.Count == 0 && wait)
                        Monitor.Wait(Items, running ? WAIT_RUNNING : WAIT_STOPPED);
                    if (Items.Count == 0)
                        return;
                    item = Items.Dequeue();
                }

                // Execute
                try
                {
                    item.Action();
                }
                catch (Exception e)
                {
                    item.Error = e;
                }

                // Inform the waiting thread
                lock (Items)
                {
                    item.Done = true;
                    Monitor.PulseAll(Items);
                }

                // E.g. after a 'continue' the Z80 has to run now.
                if (Commands.LeaveTick)
                {
                    Commands.LeaveTick = false;
                    return;
                }
                wait = true;
            }
        }
    }
}
