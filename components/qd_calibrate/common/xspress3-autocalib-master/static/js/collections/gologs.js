define(['backbone.paginator', 'utils/kvcollection'], function(PageableCollection, KVCollection) {

    var GOLog = Backbone.Model.extend({
        idAttribute: 'channel',
    })

    return PageableCollection.extend(_.extend({}, KVCollection, {
        model: GOLog,
        url: '/server/gains/summary',
        mode: 'client',

        keyAttribute: 'date',
        valueAttribute: 'date',
       
        state: {
            pageSize: 9999,
        },
    }))
  
})