// Standalone continuous-time ns-3 reference for the single-link FIFO only.
#include <ns3/core-module.h>
#include <ns3/network-module.h>
#include <ns3/point-to-point-module.h>
#include <iostream>
#include <map>
using namespace ns3;
static std::map<uint64_t,Time> issued;
static int received;
static double sumMs;

static bool Receive(Ptr<NetDevice>, Ptr<const Packet> p, uint16_t, const Address&) {
    sumMs += (Simulator::Now() - issued.at(p->GetUid())).GetSeconds()*1000;
    ++received;
    return true;
}

int main() {
    std::cout << "bps,offered,delivered,dropped,pending,mean_ms\n";
    for (int bps : {1345700, 2431700, 3671300}) {
        received = 0;
        sumMs = 0;
        issued.clear();
        NodeContainer nodes;
        nodes.Create(2);
        PointToPointHelper link;
        link.SetDeviceAttribute("DataRate",DataRateValue(DataRate(bps)));
        link.SetChannelAttribute("Delay",TimeValue(NanoSeconds(0)));
        // 63 waiting plus the packet currently on the wire.
        link.SetQueue("ns3::DropTailQueue<Packet>", "MaxSize", QueueSizeValue(QueueSize("63p")));
        auto devices = link.Install(nodes);
        auto src = devices.Get(0);
        devices.Get(1)->SetReceiveCallback(MakeCallback(&Receive));
        int dropped = 0;
        for (int tick=0; tick<1000; tick++) {
            Simulator::Schedule(MilliSeconds(tick*10), [src,tick,&dropped]() {
                for (int i=0; i<2+tick%2; ++i) {
                    auto packet = Create<Packet>(1498); // 2-byte PPP header
                    issued.emplace(packet->GetUid(),Simulator::Now());
                    if (!src->Send(packet,src->GetBroadcast(),0x0800)) ++dropped;
                }
            });
        }
        Simulator::Stop(Seconds(10)+NanoSeconds(1));
        Simulator::Run();
        std::cout << bps << "," << issued.size() << "," << received << "," << dropped
                  << "," << issued.size()-received-dropped << "," << sumMs/received << "\n";
        Simulator::Destroy();
    }
}
