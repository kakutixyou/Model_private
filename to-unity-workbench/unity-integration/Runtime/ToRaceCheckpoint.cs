using UnityEngine;

namespace KartRacerKit.Racing
{
    public class ToRaceCheckpoint : MonoBehaviour
    {
        [SerializeField] private int totalCheckpoints = 3;
        [SerializeField] private int totalLaps = 3;
        public void Configure(int checkpointCount, int laps) { totalCheckpoints = Mathf.Max(1, checkpointCount); totalLaps = Mathf.Max(1, laps); }
    }
}
