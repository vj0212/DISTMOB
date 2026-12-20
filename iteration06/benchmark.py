"""Host timing. Includes 24 location queries, rate conversion and one assignment."""
from time import perf_counter_ns
import csv
import numpy as np
from experiment import OUT, build_maps, motion, sources, survey, radio, gap, plans

if __name__=='__main__':
    x,y = survey(801,24,sources(801))
    methods,_ = build_maps(801,x,y)
    loc,demand = motion(801)
    with (OUT/'runtime.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['method','median_us','p95_us'])
        for label,fn in methods.items():
            elapsed = []
            for j in range(1020):
                i = j%240
                start = perf_counter_ns()
                prediction = radio(fn(loc[i]))
                plans(gap(prediction,demand[i,:,None])[None],801,.55)
                elapsed.append((perf_counter_ns()-start)/1000)
            writer.writerow([label,*np.percentile(elapsed[20:],[50,95])])
