a = {'SGSRC03R': {'DMC01': {'A': {'.DVAL': {}}}}}
b = {'SGSRC03R': {'DMC01': {'B': {'.DVAL': {}}}}}

a['SGSRC03R']['DMC01']['A'] 
a['SGSRC03R']['DMC01'] =






c = {a.items() + b.items() + [(k, a[k] + b[k]) for k in set(a) & set(b)]}

In [5]: a['SGSRC03R']['DMC01']['A']                                             
Out[5]: {'.DVAL': {}}

In [6]: a['SGSRC03R']['DMC01']['B'] = {'.DVAL': {}}                             

In [7]: a                                                                       
Out[7]: {'SGSRC03R': {'DMC01': {'A': {'.DVAL': {}}, 'B': {'.DVAL': {}}}}}

In [8]:     

for d in (a, b): # you can list as many input dicts as you want here
    for key, value in d.items():
        
        dd[key] = value

# Python code to demonstrate combining
# two dictionaries having same key
 
# initialising dictionaries
ini_dictionary1 = {'nikhil': 1, 'akash' : 5,
              'manjeet' : 10, 'akshat' : 15}
ini_dictionary2 = {'akash' : 7, 'akshat' : 5,
                                    'm' : 15}
 
# printing initial dictionaries
print ("initial 1st dictionary", str(ini_dictionary1))
print ("initial 2nd dictionary", str(ini_dictionary2))
 
# combining dictionaries
# using dict comprehension and set
final_dictionary =  {x: ini_dictionary1.items() + ini_dictionary2.get(x, 0)
                    for x in set(ini_dictionary1).union(ini_dictionary2)}
 
# printing final result
print ("final dictionary", str(final_dictionary))
