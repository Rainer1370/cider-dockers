define(['backbone.paginator', 'utils/kvcollection'], function(PageableCollection, KVCollection) {

    var Module = Backbone.Model.extend({
        idAttribute: 'module',
    })

    return PageableCollection.extend(_.extend({}, KVCollection, {
    	model: Module,
        url: '/module/list',
        mode: 'client',

        keyAttribute: 'module',
        valueAttribute: 'module',
                        
        comparator: 'module',

        state: {
            pageSize: 9999,
        },
    }))
  
})